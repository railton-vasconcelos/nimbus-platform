from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from . import views


@login_required
def awaiting_review_view(request):
    """Tela de aguardando análise do cadastro."""
    return render(request, 'accounts/awaiting_review_placeholder.html', {'show_navbar': False})


@login_required
def rejected_view(request):
    """Tela de cadastro reprovado com dados reais do perfil."""
    return render(request, 'accounts/rejected.html', {
        'perfil': request.user.perfil,
        'show_navbar': False,
    })


urlpatterns = [
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('registro/', views.RegisterView.as_view(), name='register'),

    # Fluxo de onboarding
    path('completar-perfil/', views.OnboardingView.as_view(), name='onboarding'),
    path('aguardando-analise/', awaiting_review_view, name='awaiting_review'),
    path('reprovado/', rejected_view, name='rejected'),

    # Perfil
    path('perfil/', views.ProfileView.as_view(), name='profile'),
    path('perfil/editar/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('documento/<str:filename>/', views.ServeDocumentView.as_view(), name='serve_document'),

    # Push notifications
    path('push/subscribe/', views.SavePushSubscriptionView.as_view(), name='push_subscribe'),

    # Recuperação de senha (Django built-in com templates customizados)
    path('senha/reset/', auth_views.PasswordResetView.as_view(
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
