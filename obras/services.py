"""Regras de emissão e correção que precisam preservar o histórico."""

from django.db import transaction
from django.utils import timezone

from .models import BusinessProfile, Payment


def issue_proposal(proposal, job, previous=None):
    """Executada na transação que valida a obra e a versão anterior."""
    proposal.job = job
    proposal.previous = previous
    profile = BusinessProfile.objects.filter(owner_id=job.owner_id).first()
    if profile:
        proposal.issuer = profile.name
        proposal.contact = profile.contact
    if previous and previous.status == "Pendente":
        previous.status = "Substituído"
        previous.decided = timezone.now()
        previous.save(update_fields=["status", "decided"])
    proposal.save()
    return proposal


@transaction.atomic
def void_receipt(*, owner, proposal_id, payment_id, reason):
    """Uma única transição, mesmo se o formulário for reenviado."""
    reason = reason.strip()
    if not reason:
        raise ValueError("Informe o motivo da anulação.")
    updated = Payment.objects.filter(
        pk=payment_id,
        proposal_id=proposal_id,
        proposal__job__owner=owner,
        proposal__job__archived=False,
        proposal__status="Aprovado",
        voided_at__isnull=True,
    ).update(voided_at=timezone.now(), void_reason=reason)
    return bool(updated)
