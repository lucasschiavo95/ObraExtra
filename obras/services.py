"""Regras de emissão e correção que precisam preservar o histórico."""

from django.db import transaction
from django.utils import timezone

from .models import BusinessProfile, Payment, ProposalImage


def issue_proposal(proposal, job, previous=None, *, photos=(), drop_photos=False):
    """Executada na transação que valida a obra e a versão anterior."""
    proposal.job = job
    proposal.previous = previous
    profile = BusinessProfile.objects.filter(owner_id=job.owner_id).first()
    if profile:
        proposal.issuer = profile.name
        proposal.contact = profile.contact
        proposal.pix_key = profile.pix_key
        proposal.pix_city = profile.pix_city
    if previous and previous.status == "Pendente":
        previous.status = "Substituído"
        previous.decided = timezone.now()
        previous.save(update_fields=["status", "decided"])
    proposal.save()
    if previous and not photos and not drop_photos:
        photos = previous.images.filter(position__gt=0).values_list("data", flat=True)
    assets = [
        ProposalImage(proposal=proposal, position=i, data=data)
        for i, data in enumerate(photos, 1)
    ]
    if profile and profile.logo_data:
        assets.append(
            ProposalImage(proposal=proposal, position=0, data=profile.logo_data)
        )
    ProposalImage.objects.bulk_create(assets)
    return proposal


@transaction.atomic
def void_receipt(*, owner, proposal_id, payment_id, reason):
    """Uma única transição, mesmo se o formulário for reenviado."""
    reason = reason.strip()
    if not reason:
        raise ValueError("Informe o motivo da anulação.")
    payment = (
        Payment.objects.filter(
            pk=payment_id, proposal_id=proposal_id, proposal__job__owner=owner
        )
        .select_related("proposal")
        .first()
    )
    if (
        not payment
        or payment.proposal.pending_change
        or payment.proposal.paid < payment.value
    ):
        return False
    updated = Payment.objects.filter(
        pk=payment_id,
        proposal_id=proposal_id,
        proposal__job__owner=owner,
        proposal__job__archived=False,
        proposal__status="Aprovado",
        voided_at__isnull=True,
    ).update(voided_at=timezone.now(), void_reason=reason)
    return bool(updated)
