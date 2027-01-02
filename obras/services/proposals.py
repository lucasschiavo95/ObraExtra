"""Regras de emissão e correção que precisam preservar o histórico."""

from django.utils import timezone

from ..models import Adjustment, BusinessProfile, Proposal, ProposalImage, token


def issue_proposal(
    proposal,
    job,
    previous=None,
    *,
    profile,
    business_name=None,
    photos=(),
    drop_photos=False,
):
    """Executada na transação que valida a obra e a versão anterior."""
    proposal.job = job
    proposal.previous = previous
    if profile is None and business_name:
        profile, _ = BusinessProfile.objects.get_or_create(
            owner_id=job.owner_id, defaults={"name": business_name}
        )
    if profile:
        proposal.issuer = profile.name
        proposal.contact = profile.contact
        proposal.pix_key = profile.pix_key
        proposal.pix_city = profile.pix_city
    if previous and previous.status == Proposal.Status.PENDING:
        previous.status = Proposal.Status.REPLACED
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


def rotate_link(proposal):
    proposal.token = token()
    proposal.save(update_fields=["token"])


def cancel_pending(proposal):
    if proposal.status != Proposal.Status.PENDING:
        return False
    proposal.status = Proposal.Status.CANCELLED
    proposal.decided = timezone.now()
    proposal.save(update_fields=["status", "decided"])
    return True


def withdraw_adjustment(proposal, change_id):
    pending = proposal.pending_change
    if not pending or str(pending.pk) != change_id:
        return False
    pending.status = Adjustment.Status.WITHDRAWN
    pending.decided = timezone.now()
    pending.save(update_fields=["status", "decided"])
    return True
