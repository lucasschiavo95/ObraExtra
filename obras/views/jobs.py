from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import JobForm
from ..models import Job


@login_required
def create(request):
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
        x.label in ["Pendente", "Aprovado"]
        for x in job.extras.prefetch_related("payments")
    ):
        messages.error(
            request, "Resolva propostas e recebimentos pendentes antes de arquivar."
        )
        return redirect("job", pk)
    job.archived = not job.archived
    job.save()
    return redirect("dashboard")
