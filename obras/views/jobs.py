from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..billing import can_open
from ..forms import JobForm
from ..models import Job
from .decorators import atomic_post


@login_required
@atomic_post
def create(request):
    if not can_open(request.user):
        messages.info(
            request,
            "Você atingiu o limite de obras ativas. Arquive uma obra concluída ou altere o plano.",
        )
        return redirect("plans")
    form = JobForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        job = form.save(commit=False)
        job.owner = request.user
        job.save()
        return redirect("job", job.pk)
    return render(request, "create.html", {"form": form})


@login_required
@require_POST
@transaction.atomic
def archive(request, pk):
    job = get_object_or_404(Job, pk=pk, owner=request.user)
    if not job.archived and any(
        x.label in ["Pendente", "Aprovado", "A devolver"] or x.pending_change
        for x in job.extras.defer("confirmation").prefetch_related(
            "payments", "adjustments", "refunds"
        )
    ):
        messages.error(
            request, "Resolva propostas e recebimentos pendentes antes de arquivar."
        )
        return redirect("job", pk)
    if job.archived and not can_open(request.user):
        messages.info(request, "Para reativar, libere uma vaga ou altere o plano.")
        return redirect("plans")
    job.archived = not job.archived
    job.save()
    return redirect("dashboard")
