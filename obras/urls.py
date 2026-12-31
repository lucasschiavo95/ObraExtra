from django.contrib.auth.views import LogoutView
from django.urls import path

from obras.views import accounts, jobs, payments, proposals, reports

urlpatterns = [
    path("", reports.dashboard, name="dashboard"),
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
    path("p/<str:code>/", proposals.public, name="public"),
    path("relatorio/", reports.dashboard, {"export": True}, name="report"),
    path("relatorio/<int:pk>/", reports.dashboard, {"export": True}, name="job_report"),
]
