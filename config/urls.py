from django.contrib.auth.views import LogoutView
from django.urls import path

from obras.views import accounts, jobs, proposals, reports

urlpatterns = [
    path("", reports.dashboard),
    path("entrar/", accounts.auth),
    path("cadastro/", accounts.auth, {"signup": True}),
    path("sair/", LogoutView.as_view()),
    path("nova/", jobs.create),
    path("obra/<int:pk>/", reports.dashboard, name="job"),
    path("obra/<int:pk>/arquivo/", jobs.archive),
    path("obra/<int:job_id>/novo/", proposals.create),
    path("obra/<int:job_id>/revisar/<int:previous>/", proposals.create),
    path("adicional/<int:pk>/", proposals.detail, name="detail"),
    path("p/<str:code>/", proposals.public, name="public"),
    path("relatorio/", reports.dashboard, {"export": True}),
    path("relatorio/<int:pk>/", reports.dashboard, {"export": True}),
]
