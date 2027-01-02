import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.views.decorators.cache import never_cache

from ..forms.payments import PaymentForm
from ..forms.proposals import AdjustmentForm, ProposalForm
from ..models import Adjustment, BusinessProfile, Job, Proposal
from ..queries import proposal_details
from ..services.payments import record_refund
from ..services.proposals import (
    cancel_pending,
    issue_proposal,
    rotate_link,
    withdraw_adjustment,
)
from .decorators import atomic_post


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
            status__in=Proposal.REVISABLE,
            revision=None,
        )
        initial = {k: getattr(old, k) for k in ProposalForm.Meta.fields}
    profile = (
        BusinessProfile.objects.defer("logo_data").filter(owner=request.user).first()
    )
    form = ProposalForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        initial=initial,
        owner=request.user,
        profile=profile,
    )
    if form.is_valid():
        proposal = issue_proposal(
            form.save(commit=False),
            job,
            old,
            profile=profile,
            business_name=form.cleaned_data.get("business_name"),
            photos=form.cleaned_data["photos"],
            drop_photos=form.cleaned_data["drop_photos"],
        )
        return redirect("detail", proposal.pk)
    return TemplateResponse(
        request,
        "proposals/create.html",
        dict(
            form=form,
            job=job,
            old=old,
            profile=profile,
        ),
    )


def change_proposal(request, proposal):
    """Retorna um formulário apenas quando o lançamento exige correção."""
    action = request.POST.get("action")
    if action == "revoke":
        rotate_link(proposal)
        messages.success(request, "Link anterior desativado.")
    elif action == "cancel" and cancel_pending(proposal):
        messages.success(request, "Proposta cancelada.")
    elif action == "withdraw" and withdraw_adjustment(
        proposal, request.POST.get("change")
    ):
        messages.success(request, "Pedido de ajuste retirado.")
    elif action == "refund":
        if record_refund(
            proposal,
            change_id=request.POST.get("change"),
            amount=request.POST.get("amount"),
        ):
            messages.success(request, "Devolução registrada.")
        else:
            messages.error(request, "O valor mudou. Confira antes de confirmar.")
    elif action == "pay" and proposal.can_collect:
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
    proposal = get_object_or_404(proposal_details(), job__owner=request.user, pk=pk)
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
        "proposals/proposal.html",
        dict(x=proposal, link=link, form=form, images=proposal.images.only("position")),
    )


@login_required
@never_cache
@atomic_post
def adjust(request, pk):
    proposal = get_object_or_404(
        proposal_details(),
        pk=pk,
        job__owner=request.user,
        job__archived=False,
        status=Proposal.Status.APPROVED,
    )
    if not proposal.can_adjust:
        messages.error(request, "Resolva as pendências ou confira o valor atual.")
        return redirect("detail", pk)
    form = AdjustmentForm(
        request.POST if request.method == "POST" else None, proposal=proposal
    )
    if form.is_valid():
        Adjustment.objects.create(
            proposal=proposal, original=proposal.net_total, **form.cleaned_data
        )
        messages.success(
            request, "Envie o link ao cliente para que ele confirme o ajuste."
        )
        return redirect("detail", pk)
    return TemplateResponse(
        request, "proposals/adjust.html", dict(x=proposal, form=form)
    )
