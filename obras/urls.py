from django.conf import settings
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from obras.views import (
    accounts,
    commercial,
    decisions,
    images,
    jobs,
    payments,
    proposals,
    recovery,
    reports,
)

urlpatterns = [
    path(
        "privacidade/",
        TemplateView.as_view(
            template_name="legal/privacy.html",
            extra_context={
                "operator": settings.SERVICE_OPERATOR,
                "contact": settings.PRIVACY_CONTACT,
            },
        ),
        name="privacy",
    ),
    path(
        "termos/", TemplateView.as_view(template_name="legal/terms.html"), name="terms"
    ),
    path("conta/verificar/", accounts.verify_email, name="verify_email"),
    path("adicional/<int:pk>/ajuste/", proposals.adjust, name="adjust"),
    path("p/<str:code>/codigo/", decisions.request_code, name="request_code"),
    path("p/<str:code>/comprovante/", decisions.confirmation, name="confirmation"),
    path("conta/email/", accounts.change_email, name="change_email"),
    path("recuperar/", recovery.ResetRequest.as_view(), name="password_reset"),
    path(
        "recuperar/enviado/",
        TemplateView.as_view(
            template_name="accounts/recovery.html",
            extra_context={
                "title": "Confira seu e-mail",
                "notice": "Se o endereço estiver cadastrado, você receberá instruções para criar uma nova senha.",
            },
        ),
        name="password_reset_done",
    ),
    path(
        "recuperar/nova/<uidb64>/<token>/",
        recovery.ResetConfirm.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "recuperar/concluido/",
        TemplateView.as_view(
            template_name="accounts/recovery.html",
            extra_context={
                "title": "Senha atualizada",
                "notice": "Entre com a nova senha para acessar suas obras.",
            },
        ),
        name="password_reset_complete",
    ),
    path("", commercial.home, name="dashboard"),
    path("planos/", commercial.plans, name="plans"),
    path("planos/assinar/", commercial.checkout, name="checkout"),
    path("stripe/webhook/", commercial.webhook, name="stripe_webhook"),
    path("conta/logo/", images.logo, name="logo"),
    path("p/<str:code>/imagem/<int:position>/", images.attachment, name="attachment"),
    path("entrar/", accounts.auth, name="login"),
    path("cadastro/", accounts.auth, {"signup": True}, name="signup"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("conta/", accounts.profile, name="profile"),
    path("conta/senha/", accounts.ChangePassword.as_view(), name="password"),
    path(
        "adicional/<int:pk>/recebimento/<int:payment_id>/anular/",
        payments.void,
        name="void",
    ),
    path("nova/", jobs.create, name="new_job"),
    path("obra/<int:pk>/", reports.dashboard, name="job"),
    path("obra/<int:pk>/arquivo/", jobs.archive, name="archive"),
    path("obra/<int:job_id>/novo/", proposals.create, name="new_extra"),
    path("obra/<int:job_id>/revisar/<int:previous>/", proposals.create, name="revise"),
    path("adicional/<int:pk>/", proposals.detail, name="detail"),
    path("adicional/<int:pk>/previa/", decisions.preview, name="preview"),
    path("p/<str:code>/", decisions.public, name="public"),
    path("relatorio/", reports.dashboard, {"export": True}, name="report"),
    path("relatorio/<int:pk>/", reports.dashboard, {"export": True}, name="job_report"),
]
