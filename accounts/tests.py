from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from accounts.services import format_person_name
from .models import Perfil



class ProfileEditViewTest(TestCase):
    """Tests for ProfileEditView — edits instituicao/curso without changing status."""

    def setUp(self):
        from core.models import TipoDocumento
        TipoDocumento.objects.all().delete()
        self.client = Client()
        self.user = User.objects.create_user(
            username='aluno@test.com', email='aluno@test.com', password='testpass123'
        )
        self.perfil = self.user.perfil
        self.perfil.nome_civil = 'Aluno Teste'
        self.perfil.cpf = '12345678901'
        self.perfil.instituicao = 'UFC'
        self.perfil.curso = 'Computação'
        self.perfil.ano_ingresso = '2022.1'
        self.perfil.ano_formatura = '2026.2'
        self.perfil.rg_url = 'fake_rg.pdf'
        self.perfil.matricula_url = 'fake_matricula.pdf'
        self.perfil.status_analise = 'aprovado'
        self.perfil.save()
        self.url = reverse('profile_edit')

    def test_unauthenticated_user_redirected(self):
        """Unauthenticated users should be redirected to login."""
        response = self.client.post(self.url, secure=True, data= {'instituicao': 'UECE', 'curso': 'Direito'})
        self.assertEqual(response.status_code, 302)

    def test_non_approved_user_forbidden(self):
        """Users with status != aprovado are blocked (middleware redirects or view returns 403)."""
        self.perfil.status_analise = 'pendente'
        self.perfil.save()
        self.client.login(username='aluno@test.com', password='testpass123')
        response = self.client.post(self.url, secure=True, data= {'instituicao': 'UECE', 'curso': 'Direito'})
        # Middleware redirects pendente users to awaiting review page
        self.assertIn(response.status_code, [302, 403])

    def test_get_returns_edit_form(self):
        """GET should return the edit form partial."""
        self.client.login(username='aluno@test.com', password='testpass123')
        response = self.client.get(self.url, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'UFC')
        self.assertContains(response, 'Computação')

    def test_post_updates_instituicao_and_curso(self):
        """POST should update instituicao and curso fields."""
        self.client.login(username='aluno@test.com', password='testpass123')
        response = self.client.post(self.url, secure=True, data= {
            'instituicao': 'UECE',
            'curso': 'Direito',
            'ano_ingresso': '2022.1',
            'ano_formatura': '2026.2',
        })
        self.assertEqual(response.status_code, 200)
        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.instituicao, 'UECE')
        self.assertEqual(self.perfil.curso, 'Direito')

    def test_post_does_not_change_status_analise(self):
        """POST should NOT alter status_analise."""
        self.client.login(username='aluno@test.com', password='testpass123')
        self.client.post(self.url, secure=True, data= {
            'instituicao': 'IFCE',
            'curso': 'Engenharia',
            'ano_ingresso': '2022.1',
            'ano_formatura': '2026.2',
        })
        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.status_analise, 'aprovado')


    def test_post_invalid_data_returns_form_with_errors(self):
        """POST with empty fields should return form errors."""
        self.client.login(username='aluno@test.com', password='testpass123')
        response = self.client.post(self.url, secure=True, data= {
            'instituicao': '',
            'curso': '',
        })
        self.assertEqual(response.status_code, 200)
        # Should re-render form with error messages
        self.assertContains(response, 'obrigat')

    def test_post_does_not_change_other_fields(self):
        """POST should not alter nome_completo, cpf, or other fields."""
        self.client.login(username='aluno@test.com', password='testpass123')
        self.client.post(self.url, secure=True, data= {
            'instituicao': 'UECE',
            'curso': 'Direito',
        })
        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.nome_completo, 'Aluno Teste')
        self.assertEqual(self.perfil.cpf, '12345678901')
        self.assertEqual(self.perfil.ano_ingresso, '2022.1')
        self.assertEqual(self.perfil.ano_formatura, '2026.2')


class FormatPersonNameTest(TestCase):
    """Testa sanitização e padronização de nomes."""

    def test_trim_e_title_case_com_acentos(self):
        self.assertEqual(
            format_person_name('  joÃO DA siLva  '),
            'João da Silva'
        )

    def test_conectivos_minusculos(self):
        self.assertEqual(
            format_person_name('MARIA DE LOURDES'),
            'Maria de Lourdes'
        )

    def test_conjuncao_e_minuscula(self):
        self.assertEqual(
            format_person_name('ana clara e souza'),
            'Ana Clara e Souza'
        )

    def test_espacos_multiplos_colapsados(self):
        self.assertEqual(
            format_person_name('carlos    eduardo'),
            'Carlos Eduardo'
        )

    def test_string_vazia(self):
        self.assertEqual(format_person_name(''), '')

    def test_primeira_palavra_nunca_e_conectivo(self):
        # Mesmo "de" como primeira palavra deve ficar Title Case
        self.assertEqual(
            format_person_name('de souza'),
            'De Souza'
        )

    def test_todos_conectivos(self):
        self.assertEqual(
            format_person_name('JOSÉ DAS DORES DOS SANTOS'),
            'José das Dores dos Santos'
        )




class MultiDocumentOnboardingTest(TestCase):
    """Testa upload de multiplos arquivos por tipo de documento e reenvio apos reprovacao."""

    def setUp(self):
        from core.models import TipoDocumento, Instituicao, Curso
        from accounts.models import DocumentoAluno
        TipoDocumento.objects.all().delete()
        DocumentoAluno.objects.all().delete()

        inst = Instituicao.objects.create(nome='UFC', ativo=True)
        Curso.objects.create(nome='Engenharia', ativo=True)

        self.tipo_rg = TipoDocumento.objects.create(
            nome='Identidade (RG)',
            descricao='Frente e verso do RG',
            obrigatorio=True,
            ativo=True,
            formato_aceito='ambos',
            ordem=1
        )
        self.tipo_mat = TipoDocumento.objects.create(
            nome='Comprovante de Matrícula',
            descricao='Comprovante atualizado',
            obrigatorio=True,
            ativo=True,
            formato_aceito='pdf',
            ordem=2
        )

        self.client = Client()
        self.user = User.objects.create_user(
            username='candidato@test.com',
            email='candidato@test.com',
            password='testpass123'
        )
        self.perfil = self.user.perfil
        self.perfil.status_analise = 'pendente'
        self.perfil.save()
        self.url = reverse('onboarding')

    def test_upload_multi_arquivos_rg_e_resubmissao_reprovado(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from accounts.models import DocumentoAluno

        self.client.login(username='candidato@test.com', password='testpass123')

        # Fake files com magic bytes validos
        rg_frente = SimpleUploadedFile(
            'rg_frente.jpg',
            b'\xff\xd8\xff\xe0' + b'fake_jpeg_content_frente',
            content_type='image/jpeg'
        )
        rg_verso = SimpleUploadedFile(
            'rg_verso.jpg',
            b'\xff\xd8\xff\xe0' + b'fake_jpeg_content_verso',
            content_type='image/jpeg'
        )
        mat_pdf = SimpleUploadedFile(
            'matricula.pdf',
            b'%PDF-1.4 fake pdf content',
            content_type='application/pdf'
        )

        post_data = {
            'nome_completo': 'Candidato Multi Docs',
            'cpf': '52998224725',
            'instituicao': 'UFC',
            'curso': 'Engenharia',
            'ano_ingresso': '2022.1',
            'ano_formatura': '2026.2',
            'whatsapp': '85999998888',
            f'doc_{self.tipo_rg.pk}': [rg_frente, rg_verso],
            f'doc_{self.tipo_mat.pk}': [mat_pdf],
        }

        response = self.client.post(self.url, secure=True, data= post_data)
        self.assertEqual(response.status_code, 302)

        docs_rg = DocumentoAluno.objects.filter(perfil=self.perfil, tipo_documento=self.tipo_rg)
        self.assertEqual(docs_rg.count(), 2)

        docs_mat = DocumentoAluno.objects.filter(perfil=self.perfil, tipo_documento=self.tipo_mat)
        self.assertEqual(docs_mat.count(), 1)

        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.status_analise, 'pendente')
        self.assertTrue(bool(self.perfil.rg_url))
        self.assertTrue(bool(self.perfil.matricula_url))

        # Simular reprovacao pelo administrador
        self.perfil.status_analise = 'reprovado'
        self.perfil.motivo_rejeicao = 'Documento ilegivel'
        self.perfil.save()

        # Reenvio: usuario corrige anexando novas imagens para RG
        novo_rg_frente = SimpleUploadedFile(
            'novo_rg_frente.jpg',
            b'\xff\xd8\xff\xe0' + b'fake_jpeg_content_frente_novo',
            content_type='image/jpeg'
        )
        novo_rg_verso = SimpleUploadedFile(
            'novo_rg_verso.jpg',
            b'\xff\xd8\xff\xe0' + b'fake_jpeg_content_verso_novo',
            content_type='image/jpeg'
        )

        post_data_resubmit = {
            'nome_completo': 'Candidato Multi Docs Corrigido',
            'cpf': '52998224725',
            'instituicao': 'UFC',
            'curso': 'Engenharia',
            'ano_ingresso': '2022.1',
            'ano_formatura': '2026.2',
            'whatsapp': '85999998888',
            f'doc_{self.tipo_rg.pk}': [novo_rg_frente, novo_rg_verso],
        }

        response_resubmit = self.client.post(self.url, secure=True, data= post_data_resubmit)
        self.assertEqual(response_resubmit.status_code, 302)

        docs_rg_after = DocumentoAluno.objects.filter(perfil=self.perfil, tipo_documento=self.tipo_rg)
        self.assertEqual(docs_rg_after.count(), 2)
        # O documento da matricula continuou mantido da submissao original
        docs_mat_after = DocumentoAluno.objects.filter(perfil=self.perfil, tipo_documento=self.tipo_mat)
        self.assertEqual(docs_mat_after.count(), 1)

        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.status_analise, 'pendente')
        self.assertEqual(self.perfil.motivo_rejeicao, '')
