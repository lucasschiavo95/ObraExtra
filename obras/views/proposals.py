import uuid
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from ..forms import Decision, ExtraForm, PaymentForm
from ..models import Job, Proposal, token
from ..services import issue_proposal


def atomic_post(view):
    """O SQLite usa IMMEDIATE. Reserve a escrita apenas para o POST, antes de validar o estado."""
    write = transaction.atomic(view)

    @wraps(view)
    @require_http_methods(["GET", "HEAD", "POST"])
    def dispatch(request, *args, **kwargs):
        handler = write if request.method == "POST" else view
        return handler(request, *args, **kwargs)

    return dispatch


def get_proposal(**filters):
    queryset = Proposal.objects.select_related("job").prefetch_related("payments")
    return get_object_or_404(queryset, **filters)


@login_required
@atomic_post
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
        proposal = issue_proposal(form.save(commit=False), job, old)
        return redirect("detail", proposal.pk)
    return TemplateResponse(request, "create.html", dict(form=form, job=job, old=old))


def change_proposal(request, proposal):
    """Retorna um formulário apenas quando o lançamento exige correção."""
    action = request.POST.get("action")
    if action == "revoke":
        proposal.token = token()
        proposal.save(update_fields=["token"])
        messages.success(request, "Link anterior desativado.")
    elif action == "cancel" and proposal.status == "Pendente":
        proposal.status = "Cancelado"
        proposal.decided = timezone.now()
        proposal.save(update_fields=["status", "decided"])
    elif action == "pay" and proposal.label == "Aprovado" and not proposal.job.archived:
        form = PaymentForm(request.POST, proposal=proposal)
        if not form.is_valid():
            if form.has_error("receipt"):
                messages.error(
                    request,
                    "Identificador inválido ou já utilizado. Confira o histórico.",
                )
                return None
            return form
        form.save()
        messages.success(request, "Recebimento registrado.")
    else:
        messages.error(request, "A proposta mudou. Confira o estado atual.")
    return None


@login_required
@never_cache
@atomic_post
def detail(request, pk):
    proposal = get_proposal(job__owner=request.user, pk=pk)
    if request.method == "POST":
        form = change_proposal(request, proposal)
        if form is None:
            return redirect("detail", pk)
    else:
        form = PaymentForm(
            proposal=proposal,
            initial={"receipt": uuid.uuid4(), "value": proposal.balance},
        )
    link = request.build_absolute_uri(reverse("public", args=[proposal.token]))
    return TemplateResponse(
        request, "proposal.html", dict(x=proposal, link=link, form=form)
    )


@never_cache
@atomic_post
def public(request, code):
    proposal = get_proposal(token=code)
    form = Decision(request.POST if request.method == "POST" else None)
    if proposal.status == "Pendente" and form.is_valid():
        proposal.status = form.cleaned_data["action"]
        proposal.signer = form.cleaned_data["signer"]
        proposal.note = form.cleaned_data["note"]
        proposal.decided = timezone.now()
        proposal.save(update_fields=["status", "signer", "note", "decided"])
        return redirect("public", code)
    return TemplateResponse(
        request, "proposal.html", dict(x=proposal, form=form, public=True)
    )
