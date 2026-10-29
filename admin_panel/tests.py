from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from accounts.models import Perfil
from core.models import ConfiguracaoOnibus, PontoEmbarque, Inscricao


class ExportarListaTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@test.com',
            password='password123'
        )
        self.perfil_admin = self.admin_user.perfil
        self.perfil_admin.role = Perfil.Role.ADMIN
        self.perfil_admin.status_analise = Perfil.StatusAnalise.APROVADO
        self.perfil_admin.nome_civil = 'Admin Teste'
        self.perfil_admin.cpf = '11122233344'
        self.perfil_admin.instituicao = 'UFC'
        self.perfil_admin.curso = 'TI'
        self.perfil_admin.ano_ingresso = '2020.1'
        self.perfil_admin.ano_formatura = '2024.2'
        self.perfil_admin.save()

        self.student_user = User.objects.create_user(
            username='student_test',
            email='student@test.com',
            password='password123'
        )
        self.perfil_student = self.student_user.perfil
        self.perfil_student.role = Perfil.Role.ESTUDANTE
        self.perfil_student.status_analise = Perfil.StatusAnalise.APROVADO
        self.perfil_student.nome_civil = 'Aluno Teste'
        self.perfil_student.cpf = '99988877766'
        self.perfil_student.instituicao = 'UFC'
        self.perfil_student.curso = 'Computacao'
        self.perfil_student.ano_ingresso = '2021.1'
        self.perfil_student.ano_formatura = '2025.2'
        self.perfil_student.save()

        self.config, _ = ConfiguracaoOnibus.objects.get_or_create(
            pk=1,
            defaults={
                'capacidade': 40,
                'dia_viagem_ida': 5,
                'horario_ida': '18:00',
                'dia_viagem_volta': 7,
                'horario_volta': '18:00',
                'dia_abertura': 1,
                'hora_abertura': '08:00',
                'dia_fechamento': 4,
                'hora_fechamento': '23:59',
            }
        )

        self.ponto_ida = PontoEmbarque.objects.create(
            nome='Pracinha',
            trecho=PontoEmbarque.Trecho.IDA,
            ordem=1,
            ativo=True
        )
        self.ponto_volta = PontoEmbarque.objects.create(
            nome='Pici',
            trecho=PontoEmbarque.Trecho.VOLTA,
            ordem=1,
            ativo=True
        )

        self.inscricao = Inscricao.objects.create(
            perfil=self.perfil_student,
            ponto_ida=self.ponto_ida,
            ponto_volta=self.ponto_volta,
            status_ida=Inscricao.Status.CONFIRMADO,
            status_volta=Inscricao.Status.LISTA_ESPERA,
        )

        self.client.force_login(self.admin_user)

    def test_exportar_xlsx_ida_volta_ambos(self):
        for trecho in ('ida', 'volta', 'ambos'):
            url = f"{reverse('admin_panel:admin_exportar_xlsx')}?trecho={trecho}"
            response = self.client.get(url, secure=True)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response['Content-Type'],
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            self.assertIn(f'attachment; filename="lista_{trecho}_', response['Content-Disposition'])
            self.assertIn('.xlsx', response['Content-Disposition'])

    def test_exportar_pdf_download_direto_formato_pdf(self):
        for trecho in ('ida', 'volta', 'ambos'):
            url = f"{reverse('admin_panel:admin_exportar_xlsx')}?trecho={trecho}&formato=pdf"
            response = self.client.get(url, secure=True)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn(f'attachment; filename="lista_{trecho}_', response['Content-Disposition'])
            self.assertIn('.pdf', response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF'))

    def test_exportar_pdf_download_direto_formato_print(self):
        """Compatibilidade retroativa: formato=print agora também baixa o PDF diretamente."""
        for trecho in ('ida', 'volta', 'ambos'):
            url = f"{reverse('admin_panel:admin_exportar_xlsx')}?trecho={trecho}&formato=print"
            response = self.client.get(url, secure=True)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn(f'attachment; filename="lista_{trecho}_', response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF'))

    def test_metricas_template_links_pdf_sem_target_blank(self):
        url = reverse('admin_panel:admin_metricas')
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        
        self.assertIn('formato=pdf', content)
        self.assertNotIn('formato=print" target="_blank"', content)
        self.assertIn('Exportar lista (PDF)', content)

    def test_remocao_botao_whatsapp(self):
        from django.template.loader import render_to_string
        rendered = render_to_string('admin_panel/lista_print_multi.html', {'trecho': 'ambos'})
        self.assertNotIn('Compartilhar no WhatsApp', rendered)
        self.assertNotIn('compartilharWhatsApp', rendered)
        self.assertNotIn('btn-whatsapp', rendered)

    def test_gerar_download_token_e_consumo(self):
        # 1. Gera token
        url_token = f"{reverse('admin_panel:admin_gerar_download_token')}?trecho=ida&formato=pdf"
        response = self.client.get(url_token, secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('token', data)
        self.assertIn('http://', data['external_url'])
        self.assertIn('download-token', data['external_url'])

        token = data['token']

        # 2. Consome o token sem autenticação (como faria o navegador externo)
        unauth_client = Client()
        url_download = reverse('admin_panel:admin_download_token', kwargs={'token': token})
        resp_download = unauth_client.get(url_download, secure=True)
        self.assertEqual(resp_download.status_code, 200)
        self.assertEqual(resp_download['Content-Type'], 'application/pdf')
        self.assertTrue(resp_download.content.startswith(b'%PDF'))

    def test_download_token_invalido_ou_expirado(self):
        unauth_client = Client()
        url_download = reverse('admin_panel:admin_download_token', kwargs={'token': 'token-falso-invalido'})
        resp_download = unauth_client.get(url_download, secure=True)
        self.assertEqual(resp_download.status_code, 403)

    def test_metricas_template_possui_script_download_app(self):
        url = reverse('admin_panel:admin_metricas')
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('handleExportClick', content)
        self.assertIn('/admin-painel/exportar-token/', content)

    def _get_config_post_data(self, **overrides):
        data = {
            'capacidade': 40,
            'dia_viagem_ida': 5,
            'horario_ida': '18:00',
            'dia_viagem_volta': 7,
            'horario_volta': '18:00',
            'dia_abertura': 1,
            'hora_abertura': '08:00',
            'dia_fechamento': 4,
            'hora_fechamento': '23:59',
            'minutos_fechar_antes_ida': 30,
            'minutos_reabrir_apos_ida': 60,
            'minutos_fechar_antes_volta': 30,
            'minutos_reabrir_apos_volta': 60,
            'reset_mode': 'antes_abertura',
            'reset_minutos_antes_abertura': 60,
            'reset_dia': 1,
            'reset_hora': '07:00',
            'senha_motorista': '',
        }
        data.update(overrides)
        return data

    def test_senha_motorista_preservada_quando_vazia_ao_salvar_config(self):
        self.config.senha_motorista = 'senha_segura_123'
        self.config.save()

        url = reverse('admin_panel:admin_config')
        post_data = self._get_config_post_data(capacidade=45, senha_motorista='')
        response = self.client.post(url, post_data, secure=True)
        self.assertEqual(response.status_code, 302)

        config_atualizada = ConfiguracaoOnibus.load()
        self.assertEqual(config_atualizada.capacidade, 45)
        self.assertEqual(config_atualizada.senha_motorista, 'senha_segura_123')

    def test_senha_motorista_alterada_quando_preenchida(self):
        self.config.senha_motorista = 'senha_antiga'
        self.config.save()

        url = reverse('admin_panel:admin_config')
        post_data = self._get_config_post_data(senha_motorista='nova_senha_456')
        response = self.client.post(url, post_data, secure=True)
        self.assertEqual(response.status_code, 302)

        config_atualizada = ConfiguracaoOnibus.load()
        self.assertEqual(config_atualizada.senha_motorista, 'nova_senha_456')

    def test_senha_motorista_desativada_com_checkbox(self):
        self.config.senha_motorista = 'senha_ativa'
        self.config.save()

        url = reverse('admin_panel:admin_config')
        post_data = self._get_config_post_data(desativar_senha_motorista='on', senha_motorista='')
        response = self.client.post(url, post_data, secure=True)
        self.assertEqual(response.status_code, 302)

        config_atualizada = ConfiguracaoOnibus.load()
        self.assertEqual(config_atualizada.senha_motorista, '')
