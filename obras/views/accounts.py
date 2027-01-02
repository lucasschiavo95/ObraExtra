from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache

from ..forms.accounts import ProfileForm, RecoveryEmail, Signup
from ..models import BusinessProfile, EmailVerification
from ..services.verification import (
    account_scope,
    change_address,
    consume,
    send_code,
    verified,
)
from .decorators import atomic_post


def auth(request, signup=False):
    if request.user.is_authenticated:
        return redirect("dashboard")
    key = "attempts:" + request.META.get("REMOTE_ADDR", "")
    if request.method == "POST":
        cache.add(key, 0, 300)
        if cache.incr(key) > 25:
            return HttpResponse("Muitas tentativas. Aguarde cinco minutos.", status=429)
    data = request.POST if request.method == "POST" else None
    form = Signup(data) if signup else AuthenticationForm(request, data)
    if form.is_valid():
        login(request, form.save() if signup else form.get_user())
        if signup:
            invite(request, request.user, signup=True)
        return redirect("dashboard")
    return render(request, "accounts/auth.html", {"form": form, "signup": signup})


@login_required
@never_cache
def profile(request):
    instance = BusinessProfile.objects.filter(owner=request.user).first()
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=instance,
    )
    if form.is_valid():
        profile = form.save(commit=False)
        profile.owner = request.user
        if form.cleaned_data["remove_logo"]:
            profile.logo_data = None
        elif form.cleaned_data["logo"]:
            profile.logo_data = form.cleaned_data["logo"]
        profile.save()
        messages.success(
            request, "Perfil salvo. Os dados aparecerão nas próximas propostas."
        )
        return redirect("profile")
    return render(
        request,
        "accounts/profile.html",
        {"form": form, "verified": verified(request.user)},
    )


class ChangePassword(LoginRequiredMixin, PasswordChangeView):
    template_name = "accounts/password.html"
    success_url = reverse_lazy("profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Senha alterada.")
        return response


@login_required
@never_cache
@atomic_post
def verify_email(request):
    first_access = request.GET.get("origem") == "inicio"
    destination = "dashboard" if first_access else "profile"
    user = request.user
    if not user.email or verified(user):
        return redirect(destination)
    if request.method == "POST":
        if request.POST.get("action") == "request":
            transaction.on_commit(lambda: invite(request, user))
            return redirect(request.get_full_path())
        if consume(
            user.email, account_scope(user), request.POST.get("code", "").strip()
        ):
            EmailVerification.objects.update_or_create(
                owner=user, defaults={"address": user.email}
            )
            messages.success(request, "E-mail verificado.")
            return redirect(destination)
        messages.error(
            request, "Código inválido, expirado ou sem tentativas restantes."
        )
    return render(request, "accounts/verify_email.html", {"first_access": first_access})


@login_required
@never_cache
def change_email(request):
    form = RecoveryEmail(
        request.POST if request.method == "POST" else None,
        initial={"email": request.user.email},
    )
    if form.is_valid():
        if request.user.check_password(form.cleaned_data["password"]):
            user = request.user
            address = form.cleaned_data["email"]
            if address == user.email:
                return redirect("profile" if verified(user) else "verify_email")
            change_address(user, address)
            transaction.on_commit(lambda: invite(request, user))
            return redirect("verify_email")
        form.add_error("password", "Senha incorreta.")
    return render(
        request,
        "accounts/recovery.html",
        dict(form=form, title="E-mail de recuperação", button="Salvar endereço"),
    )


def invite(request, user, *, signup=False):
    error = send_code(
        user.email, account_scope(user), "ObraExtra · Verifique seu e-mail"
    )
    if error:
        messages.warning(request, error)
    else:
        messages.success(
            request,
            "Enviamos um código ao seu e-mail. Ele vale por 10 minutos.",
            extra_tags="verify-account" if signup else "",
        )
