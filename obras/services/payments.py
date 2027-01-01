from django.db import transaction
from django.utils import timezone

from ..models import Payment, Proposal, Refund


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
        .defer("proposal__confirmation")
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
        proposal__status=Proposal.Status.APPROVED,
        voided_at__isnull=True,
    ).update(voided_at=timezone.now(), void_reason=reason)
    return bool(updated)


def record_refund(proposal, *, change_id, amount):
    """Registra somente o excedente que a tela exibiu para o último ajuste aceito."""
    change = proposal.last_accepted
    if not change or proposal.job.archived or change_id != str(change.pk):
        return False
    due = proposal.refund_due
    if not due or str(due) != amount:
        return False
    Refund.objects.create(proposal=proposal, value=due)
    return True
