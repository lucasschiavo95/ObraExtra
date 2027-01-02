"""Resposta pelo link privado e comprovante independente dos eventos financeiros."""

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from ..forms.proposals import DecisionForm
from ..models import Proposal
from ..queries import proposal_details
from ..services.decisions import record_decision
from ..services.pix import pix_context
from ..services.verification import decision_scope, send_code
from .decorators import atomic_post


@require_POST
@never_cache
def request_code(request, code):
    proposal = get_object_or_404(proposal_details(), token=code)
    if not proposal.client_email or not proposal.can_decide:
        raise Http404
    error = send_code(
        proposal.client_email,
        decision_scope(proposal),
        f"ObraExtra · Resposta à proposta #{proposal.pk}",
    )
    return redirect(
        reverse("public", args=[code])
        + ("?envio=erro" if error else "?envio=ok")
        + "#resposta"
    )


@never_cache
def confirmation(request, code):
    proposal = get_object_or_404(
        Proposal.objects.only("confirmation").exclude(confirmation=""), token=code
    )
    response = HttpResponse(proposal.confirmation)
    response["Content-Disposition"] = (
        f'attachment; filename="proposta-{proposal.pk}.html"'
    )
    response["Content-Security-Policy"] = (
        "default-src 'none'; img-src data:; style-src 'unsafe-inline'"
    )
    return response


@never_cache
@atomic_post
def public(request, code):
    proposal = get_object_or_404(proposal_details(), token=code)
    form = DecisionForm(
        request.POST if request.method == "POST" else None, proposal=proposal
    )
    if proposal.can_decide and form.is_valid():
        if record_decision(proposal, **form.cleaned_data):
            return redirect("public", code)
        form.add_error("code", "Código inválido ou expirado. Peça outro se necessário.")
    return client_page(request, proposal, form)


@login_required
@never_cache
@require_safe
def preview(request, pk):
    """Mostra a visão do cliente sem abrir o fluxo de decisão."""
    proposal = get_object_or_404(proposal_details(), pk=pk, job__owner=request.user)
    return client_page(request, proposal, DecisionForm(proposal=proposal), preview=True)


def client_page(request, proposal, form, *, preview=False):
    return TemplateResponse(
        request,
        "proposals/proposal.html",
        dict(
            x=proposal,
            form=form,
            public=True,
            preview=preview,
            can_decide=proposal.can_decide,
            images=proposal.images.only("position"),
            **pix_context(proposal),
        ),
    )
