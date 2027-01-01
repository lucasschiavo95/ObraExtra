from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.core.cache import cache
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache

from ..models import EmailCode, EmailVerification
from ..verification import account_scope, digest


class Signup(UserCreationForm):
    email = forms.EmailField(label="E-mail para recuperação", max_length=254)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


class RecoveryEmail(forms.Form):
    email = forms.EmailField(label="E-mail de recuperação", max_length=254)
    password = forms.CharField(
        label="Confirme sua senha atual", widget=forms.PasswordInput
    )


@login_required
@never_cache
def change_email(request):
    form = RecoveryEmail(
        request.POST if request.method == "POST" else None,
        initial={"email": request.user.email},
    )
    if form.is_valid():
        if request.user.check_password(form.cleaned_data["password"]):
            with transaction.atomic():
                EmailVerification.objects.filter(owner=request.user).delete()
                EmailCode.objects.filter(
                    purpose=digest(account_scope(request.user))
                ).delete()
                request.user.email = form.cleaned_data["email"]
                request.user.save(update_fields=["email"])
            messages.success(
                request, "E-mail atualizado. Confira o endereço na sua conta."
            )
            return redirect("verify_email")
        form.add_error("password", "Senha incorreta.")
    return render(
        request,
        "recovery.html",
        dict(form=form, title="E-mail de recuperação", button="Salvar endereço"),
    )


class ResetRequest(PasswordResetView):
    template_name = "recovery.html"
    email_template_name = "recovery/body.txt"
    subject_template_name = "recovery/subject.txt"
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
    template_name = "recovery.html"
    success_url = reverse_lazy("password_reset_complete")
    extra_context = {
        "title": "Escolha uma nova senha",
        "button": "Salvar senha",
        "confirming": True,
    }
