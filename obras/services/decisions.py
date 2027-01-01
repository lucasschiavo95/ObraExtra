"""Decisões validadas no formulário e registradas na transação do POST."""

import base64

from django.template.loader import render_to_string
from django.utils import timezone

from ..models import Proposal
from .verification import consume, decision_scope


def freeze(proposal):
    assets = [
        {
            "position": image.position,
            "src": "data:image/jpeg;base64,"
            + base64.b64encode(image.data).decode("ascii"),
        }
        for image in proposal.images.all()
    ]
    return render_to_string(
        "proposals/confirmation.html",
        {"x": proposal, "images": assets, "proof": True},
    )


def record_decision(proposal, *, action, signer, note="", code=""):
    """Um código incorreto precisa contar como tentativa, mesmo sem registrar a decisão."""
    if proposal.client_email and not consume(
        proposal.client_email, decision_scope(proposal), code
    ):
        return False
    change = proposal.pending_change
    target = change or proposal
    target.signer = signer
    target.status = action
    target.decided = timezone.now()
    fields = ["signer", "status", "decided"]
    if not change:
        proposal.note = note
        fields.append("note")
        if proposal.status == Proposal.Status.APPROVED:
            proposal.confirmation = freeze(proposal)
            fields.append("confirmation")
    target.save(update_fields=fields)
    return True
