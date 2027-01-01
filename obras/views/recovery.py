from django.conf import settings
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.core.cache import cache
from django.shortcuts import redirect
from django.urls import reverse_lazy


class ResetRequest(PasswordResetView):
    template_name = "accounts/recovery.html"
    email_template_name = "accounts/recovery/body.txt"
    subject_template_name = "accounts/recovery/subject.txt"
    success_url = reverse_lazy("password_reset_done")
    extra_context = {
        "title": "Recuperar senha",
        "button": "Enviar link",
        "request_email": True,
    }

    def form_valid(self, form):
        key = "reset:" + self.request.META.get("REMOTE_ADDR", "")
        cache.add(key, 0, 600)
        if cache.incr(key) > 10:
            return redirect(self.success_url)
        if settings.EMAIL_BACKEND.endswith("dummy.EmailBackend"):
            form.add_error(
                None,
                "Envio de e-mail indisponível. Procure o responsável pela plataforma.",
            )
            return self.form_invalid(form)
        return super().form_valid(form)


class ResetConfirm(PasswordResetConfirmView):
    template_name = "accounts/recovery.html"
    success_url = reverse_lazy("password_reset_complete")
    extra_context = {
        "title": "Escolha uma nova senha",
        "button": "Salvar senha",
        "confirming": True,
    }
