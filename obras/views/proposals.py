import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from ..forms import Decision, ExtraForm, PaymentForm
from ..models import Job, Proposal, token


def owned(request, pk):
    return get_object_or_404(
        Proposal.objects.select_related("job").prefetch_related("payments"),
        job__owner=request.user,
        pk=pk,
    )


@login_required
@transaction.atomic
def create(request, job_id, previous=None):
    job = get_object_or_404(Job, owner=request.user, pk=job_id, archived=False)
    old = None
    initial = {}
    if previous is not None:
        old = get_object_or_404(
            Proposal,
            job=job,
            pk=previous,
            status__in=["Pendente", "Recusado"],
            revision=None,
        )
        initial = {k: getattr(old, k) for k in ExtraForm.Meta.fields}
    form = ExtraForm(
        request.POST if request.method == "POST" else None, initial=initial
    )
    if form.is_valid():
        proposal = form.save(commit=False)
        proposal.job = job
        proposal.previous = old
        if old and old.status == "Pendente":
            old.status = "Substituído"
            old.decided = timezone.now()
            old.save()
        proposal.save()
        return redirect("detail", proposal.pk)
    return render(request, "create.html", dict(form=form, job=job, old=old))


@login_required
@transaction.atomic
def detail(request, pk):
    x = owned(request, pk)
    form = PaymentForm(
        proposal=x, initial={"receipt": uuid.uuid4(), "value": x.balance}
    )
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "revoke":
            x.token = token()
            x.save()
            messages.success(request, "Link anterior desativado.")
        elif action == "cancel" and x.status == "Pendente":
            x.status = "Cancelado"
            x.decided = timezone.now()
            x.save()
        elif action == "pay" and x.label == "Aprovado":
            form = PaymentForm(request.POST, proposal=x)
            if form.is_valid():
                form.save()
                messages.success(request, "Recebimento registrado.")
                return redirect("detail", pk)
        else:
            messages.error(request, "A proposta mudou. Confira o estado atual.")
        if action != "pay":
            return redirect("detail", pk)
    link = request.build_absolute_uri(reverse("public", args=[x.token]))
    return render(request, "proposal.html", dict(x=x, link=link, form=form))


@never_cache
@transaction.atomic
def public(request, code):
    x = get_object_or_404(Proposal, token=code)
    form = Decision(request.POST if request.method == "POST" else None)
    if x.status == "Pendente" and form.is_valid():
        x.status = form.cleaned_data["action"]
        x.signer = form.cleaned_data["signer"]
        x.note = form.cleaned_data["note"]
        x.decided = timezone.now()
        x.save()
        return redirect("public", code)
    return render(request, "proposal.html", dict(x=x, form=form, public=True))
