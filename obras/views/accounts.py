from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache

from ..forms import ProfileForm
from ..models import BusinessProfile


def auth(request, signup=False):
    if request.user.is_authenticated:
        return redirect("dashboard")
    key = "attempts:" + request.META.get("REMOTE_ADDR", "")
    if request.method == "POST":
        cache.add(key, 0, 300)
        if cache.incr(key) > 25:
            return HttpResponse("Muitas tentativas. Aguarde cinco minutos.", status=429)
    data = request.POST if request.method == "POST" else None
    form = UserCreationForm(data) if signup else AuthenticationForm(request, data)
    if form.is_valid():
        login(request, form.save() if signup else form.get_user())
        return redirect("dashboard")
    return render(request, "auth.html", {"form": form, "signup": signup})


@login_required
@never_cache
def profile(request):
    instance = BusinessProfile.objects.filter(owner=request.user).first()
    form = ProfileForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    if form.is_valid():
        BusinessProfile.objects.update_or_create(
            owner=request.user, defaults=form.cleaned_data
        )
        messages.success(
            request, "Perfil salvo. Os dados aparecerão nas próximas propostas."
        )
        return redirect("profile")
    return render(request, "profile.html", {"form": form})


class ChangePassword(LoginRequiredMixin, PasswordChangeView):
    template_name = "password.html"
    success_url = reverse_lazy("profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Senha alterada.")
        return response
