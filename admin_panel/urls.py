from django.urls import path

from .views import (
    AdminDashboardView,
    CadastrosListView,
    CadastroDetailView,
    AprovarCadastroView,
    AprovarProvisorioCadastroView,
    RejeitarCadastroView,
    CadastrosSearchFragment,
    ConfigView,
    RolesView,
    AlterarRoleView,
    RolesSearchFragment,
    RotasView,
    AdicionarPontoView,
    EditarPontoView,
    DesativarPontoView,
    DeletarPontoView,
    ReativarPontoView,
    ReordenarPontosView,
    ResetSemestreView,
    FaltasHistoricoView,
    RemoverFaltaView,
    AdminInscricoesView,
    AdminEditarInscricaoView,
    AdminDeletarInscricaoView,
    AdminZerarInscricoesView,
    AdminEditarCadastroView,
    AdminDeletarCadastroView,
    InstituicoesView,
    DeletarInstituicaoView,
    DeletarCursoView,
    ImportarCSVView,
    ToggleFormularioView,
    EnviarNotificacaoView,
    ExportarListaPDFView,
    MetricasView,
    TiposDocumentoView,
    EditarTipoDocumentoView,
    ToggleTipoDocumentoView,
    AdminFaltasGeralView,
    AdminEditarFaltaView,
    AdminRateLimitView,
    AdminZerarInscricaoIndividualView,
    AdminReinserirInscricaoView,
    ExportarListaXLSXView,
    GerarDownloadTokenView,
    DownloadArquivoTokenView,
    AdminActivityLogView,
    AdminHistoricoViagensGlobalView,
    AdminRelatorioView,
    AdminDownloadRelatorioView,
    AdminContasExclusaoView,
    AdminEmailsView,
    AdminFAQView,
    AdminEditarFAQView,
    AdminDeletarFAQView,
    AdminReordenarFAQsView,
    AdminResendVerificationView,
    AdminNudgeIncompleteView,
    MotivosRejeicaoView,
    EditarMotivoRejeicaoView,
    ToggleMotivoRejeicaoView,
    DeletarMotivoRejeicaoView,
)

app_name = 'admin_panel'

urlpatterns = [
    path('', AdminDashboardView.as_view(), name='admin_dashboard'),
    path('cadastros/', CadastrosListView.as_view(), name='admin_cadastros'),
    path('cadastros/<int:perfil_id>/', CadastroDetailView.as_view(), name='admin_cadastro_detail'),
    path('cadastros/<int:perfil_id>/aprovar/', AprovarCadastroView.as_view(), name='admin_aprovar'),
    path('cadastros/<int:perfil_id>/aprovar-provisorio/', AprovarProvisorioCadastroView.as_view(), name='admin_aprovar_prov'),
    path('cadastros/<int:perfil_id>/rejeitar/', RejeitarCadastroView.as_view(), name='admin_rejeitar'),
    path('cadastros/<int:perfil_id>/editar/', AdminEditarCadastroView.as_view(), name='admin_editar_cadastro'),
    path('cadastros/<int:perfil_id>/deletar/', AdminDeletarCadastroView.as_view(), name='admin_deletar_cadastro'),
    path('htmx/cadastros/', CadastrosSearchFragment.as_view(), name='htmx_cadastros_search'),
    path('config/', ConfigView.as_view(), name='admin_config'),
    path('roles/', RolesView.as_view(), name='admin_roles'),
    path('roles/<int:perfil_id>/alterar/', AlterarRoleView.as_view(), name='admin_alterar_role'),
    path('htmx/roles/', RolesSearchFragment.as_view(), name='htmx_roles_search'),
    path('rotas/', RotasView.as_view(), name='admin_rotas'),
    path('rotas/adicionar/', AdicionarPontoView.as_view(), name='admin_add_ponto'),
    path('rotas/<int:ponto_id>/editar/', EditarPontoView.as_view(), name='admin_edit_ponto'),
    path('rotas/<int:ponto_id>/desativar/', DesativarPontoView.as_view(), name='admin_desativar_ponto'),
    path('rotas/<int:ponto_id>/reativar/', ReativarPontoView.as_view(), name='admin_reativar_ponto'),
    path('rotas/<int:ponto_id>/deletar/', DeletarPontoView.as_view(), name='admin_deletar_ponto'),
    path('rotas/reordenar/', ReordenarPontosView.as_view(), name='admin_reordenar'),
    path('inscricoes/', AdminInscricoesView.as_view(), name='admin_inscricoes'),
    path('inscricoes/<int:perfil_id>/editar/', AdminEditarInscricaoView.as_view(), name='admin_editar_inscricao'),
    path('inscricoes/<int:inscricao_id>/deletar/', AdminDeletarInscricaoView.as_view(), name='admin_deletar_inscricao'),
    path('inscricoes/zerar/', AdminZerarInscricoesView.as_view(), name='admin_zerar_inscricoes'),
    path('reset-semestre/', ResetSemestreView.as_view(), name='admin_reset_semestre'),
    path('faltas/<int:perfil_id>/', FaltasHistoricoView.as_view(), name='admin_faltas'),
    path('faltas/<int:falta_id>/remover/', RemoverFaltaView.as_view(), name='admin_remover_falta'),
    path('faltas/', AdminFaltasGeralView.as_view(), name='admin_faltas_geral'),
    path('faltas/<int:falta_id>/editar/', AdminEditarFaltaView.as_view(), name='admin_editar_falta'),

    # Instituições e Cursos
    path('instituicoes/', InstituicoesView.as_view(), name='admin_instituicoes'),
    path('instituicoes/<int:instituicao_id>/deletar/', DeletarInstituicaoView.as_view(), name='admin_del_instituicao'),
    path('cursos/<int:curso_id>/deletar/', DeletarCursoView.as_view(), name='admin_del_curso'),
    path('instituicoes/importar-csv/', ImportarCSVView.as_view(), name='admin_importar_csv'),
    path('formulario/toggle/', ToggleFormularioView.as_view(), name='admin_toggle_formulario'),
    path('notificacao/', EnviarNotificacaoView.as_view(), name='admin_enviar_notificacao'),
    path('exportar-lista/', ExportarListaPDFView.as_view(), name='admin_exportar_lista'),
    path('metricas/', MetricasView.as_view(), name='admin_metricas'),

    # Tipos de Documento
    path('documentos/', TiposDocumentoView.as_view(), name='admin_tipos_documento'),
    path('documentos/<int:tipo_id>/editar/', EditarTipoDocumentoView.as_view(), name='admin_editar_tipo_doc'),
    path('documentos/<int:tipo_id>/toggle/', ToggleTipoDocumentoView.as_view(), name='admin_toggle_tipo_doc'),

    # Rate Limit
    path('rate-limit/', AdminRateLimitView.as_view(), name='admin_rate_limit'),

    # Inscrição individual
    path('inscricoes/<int:perfil_id>/zerar/', AdminZerarInscricaoIndividualView.as_view(), name='admin_zerar_inscricao_individual'),
    path('inscricoes/<int:perfil_id>/reinserir/', AdminReinserirInscricaoView.as_view(), name='admin_reinserir_inscricao'),

    # Exportar XLSX & Download no App
    path('exportar-xlsx/', ExportarListaXLSXView.as_view(), name='admin_exportar_xlsx'),
    path('exportar-token/', GerarDownloadTokenView.as_view(), name='admin_gerar_download_token'),
    path('download-token/<str:token>/', DownloadArquivoTokenView.as_view(), name='admin_download_token'),

    # Activity Log
    path('logs/', AdminActivityLogView.as_view(), name='admin_activity_log'),

    # Histórico de Viagens
    path('historico-viagens/', AdminHistoricoViagensGlobalView.as_view(), name='admin_historico_viagens'),

    # Relatórios
    path('relatorios/', AdminRelatorioView.as_view(), name='admin_relatorios'),
    path('relatorios/<int:relatorio_id>/download/', AdminDownloadRelatorioView.as_view(), name='admin_download_relatorio'),

    # Contas em exclusão
    path('contas-exclusao/', AdminContasExclusaoView.as_view(), name='admin_contas_exclusao'),

    # Emails registrados
    path('emails/', AdminEmailsView.as_view(), name='admin_emails'),
    path('emails/<int:user_id>/reenviar-verificacao/', AdminResendVerificationView.as_view(), name='admin_resend_verification'),
    path('emails/lembrete-incompleto/', AdminNudgeIncompleteView.as_view(), name='admin_nudge_incomplete'),

    # FAQs
    path('faqs/', AdminFAQView.as_view(), name='admin_faqs'),
    path('faqs/<int:faq_id>/editar/', AdminEditarFAQView.as_view(), name='admin_editar_faq'),
    path('faqs/<int:faq_id>/deletar/', AdminDeletarFAQView.as_view(), name='admin_deletar_faq'),
    path('faqs/reordenar/', AdminReordenarFAQsView.as_view(), name='admin_reordenar_faqs'),

    # Motivos de Rejeição
    path('motivos-rejeicao/', MotivosRejeicaoView.as_view(), name='admin_motivos_rejeicao'),
    path('motivos-rejeicao/<int:motivo_id>/editar/', EditarMotivoRejeicaoView.as_view(), name='admin_editar_motivo'),
    path('motivos-rejeicao/<int:motivo_id>/toggle/', ToggleMotivoRejeicaoView.as_view(), name='admin_toggle_motivo'),
    path('motivos-rejeicao/<int:motivo_id>/deletar/', DeletarMotivoRejeicaoView.as_view(), name='admin_deletar_motivo'),
]
