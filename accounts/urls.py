from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('registro/', views.RegisterView.as_view(), name='register'),

    # Fluxo de onboarding
    path('completar-perfil/', views.OnboardingView.as_view(), name='onboarding'),
    path('aguardando-analise/', views.AwaitingReviewView.as_view(), name='awaiting_review'),
    path('reprovado/', views.RejectedView.as_view(), name='rejected'),

    # Perfil
    path('perfil/', views.ProfileView.as_view(), name='profile'),
    path('perfil/editar/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('perfil/documento/<int:doc_id>/reenviar/', views.DocumentReuploadView.as_view(), name='document_reupload'),
    path('perfil/enviar-para-analise/', views.SubmitDocsForReviewView.as_view(), name='submit_docs_review'),
    path('perfil/conquistas/', views.ConquistasView.as_view(), name='conquistas'),
    path('perfil/historico/', views.HistoricoViagensView.as_view(), name='historico_viagens'),
    path('documento/<str:filename>/', views.ServeDocumentView.as_view(), name='serve_document'),

    # Push notifications
    path('push/subscribe/', views.SavePushSubscriptionView.as_view(), name='push_subscribe'),

    # Re-autenticação para ações destrutivas
    path('confirmar-senha/', views.ConfirmPasswordView.as_view(), name='confirm_password'),

    # Exclusão de conta
    path('excluir-conta/', views.RequestAccountDeletionView.as_view(), name='delete_account'),
    path('cancelar-exclusao/', views.CancelAccountDeletionView.as_view(), name='cancel_deletion'),

    # Verificação de e-mail
    path('verificar-email/<uuid:token>/', views.VerifyEmailView.as_view(), name='verify_email'),
    path('verificar-email/enviado/', views.EmailVerificationSentView.as_view(), name='email_verification_sent'),

    # Recuperação de senha
    path('senha/reset/', views.CustomPasswordResetView.as_view(
        template_name='registration/password_reset_form.html',
        email_template_name='registration/password_reset_email.html',
        subject_template_name='registration/password_reset_subject.txt',
        success_url='/conta/senha/reset/enviado/',
    ), name='password_reset'),
    path('senha/reset/enviado/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html',
    ), name='password_reset_done'),
    path('senha/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='registration/password_reset_confirm.html',
        success_url='/conta/senha/reset/completo/',
    ), name='password_reset_confirm'),
    path('senha/reset/completo/', auth_views.PasswordResetCompleteView.as_view(
        template_name='registration/password_reset_complete.html',
    ), name='password_reset_complete'),
]
