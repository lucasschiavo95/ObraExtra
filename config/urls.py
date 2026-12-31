from django.contrib.auth.views import LogoutView
from django.urls import path
from obras import views as v

urlpatterns = [
    path("", v.dashboard),
    path("entrar/", v.auth),
    path("cadastro/", v.auth, {"signup": True}),
    path("sair/", LogoutView.as_view()),
    path("nova/", v.create),
    path("obra/<int:pk>/", v.dashboard, name="job"),
    path("obra/<int:pk>/arquivo/", v.archive),
    path("obra/<int:job_id>/novo/", v.create),
    path("obra/<int:job_id>/revisar/<int:previous>/", v.create),
    path("adicional/<int:pk>/", v.detail, name="detail"),
    path("p/<str:code>/", v.public, name="public"),
    path("relatorio/", v.dashboard, {"export": True}),
    path("relatorio/<int:pk>/", v.dashboard, {"export": True}),
]
