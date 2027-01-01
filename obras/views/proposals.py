import uuid

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from ..forms import AdjustmentForm, ExtraForm, PaymentForm
from ..models import Adjustment, Job, Proposal, Refund, token
from ..services import issue_proposal
from ..verification import verified
from .decorators import atomic_post


def get_proposal(**filters):
    queryset = (
        Proposal.objects.select_related("job")
        .defer("confirmation")
        .annotate(has_proof=~Q(confirmation=""))
        .prefetch_related("payments", "adjustments", "refunds")
    )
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
            status__in=["Pendente", "Recusado", "Revisão"],
            revision=None,
        )
        initial = {k: getattr(old, k) for k in ExtraForm.Meta.fields}
    form = ExtraForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        initial=initial,
    )
    if form.is_valid() and form.cleaned_data.get("client_email"):
        if not verified(request.user):
            form.add_error(
                "client_email", "Primeiro verifique seu e-mail em Minha conta."
            )
        elif settings.EMAIL_BACKEND.endswith("dummy.EmailBackend"):
            form.add_error("client_email", "Envio de e-mail indisponível.")
    if form.is_valid():
        proposal = issue_proposal(
            form.save(commit=False),
            job,
            old,
            photos=form.cleaned_data["photos"],
            drop_photos=form.cleaned_data["drop_photos"],
        )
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
    elif (
        action == "withdraw"
        and proposal.pending_change
        and request.POST.get("change") == str(proposal.pending_change.pk)
    ):
        proposal.adjustments.filter(status="Pendente").update(
            status="Retirado", decided=timezone.now()
        )
    elif (
        action == "refund"
        and proposal.refund_due
        and proposal.last_accepted
        and not proposal.job.archived
    ):
        if request.POST.get("amount") == str(proposal.refund_due) and request.POST.get(
            "change"
        ) == str(proposal.last_accepted.pk):
            Refund.objects.create(proposal=proposal, value=proposal.refund_due)
            messages.success(request, "Devolução registrada.")
        else:
            messages.error(request, "O valor mudou. Confira antes de confirmar.")
    elif (
        action == "pay"
        and not proposal.pending_change
        and proposal.label == "Aprovado"
        and not proposal.job.archived
    ):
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
        request,
        "proposal.html",
        dict(x=proposal, link=link, form=form, images=proposal.images.only("position")),
    )


@login_required
@never_cache
@atomic_post
def adjust(request, pk):
    x = get_proposal(
        pk=pk, job__owner=request.user, job__archived=False, status="Aprovado"
    )
    if x.pending_change or not x.net_total or x.refund_due:
        messages.error(request, "Resolva as pendências ou confira o valor atual.")
        return redirect("detail", pk)
    form = AdjustmentForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        if form.cleaned_data["value"] >= x.net_total:
            form.add_error(
                "value", "Informe um total menor que o atual ou zero para cancelar."
            )
        else:
            Adjustment.objects.create(
                proposal=x, original=x.net_total, **form.cleaned_data
            )
            messages.success(
                request, "Envie o link ao cliente para que ele confirme o ajuste."
            )
            return redirect("detail", pk)
    return TemplateResponse(request, "adjust.html", dict(x=x, form=form))
