from ..models import Proposal


def financial_summary(rows, base):
    pending = due = paid = approved = overdue = refund_due = 0
    for proposal in rows:
        if proposal.status == Proposal.Status.PENDING and not proposal.expired:
            pending += proposal.total
        elif proposal.status == Proposal.Status.APPROVED:
            approved += proposal.net_total
            overdue += proposal.overdue
            refund_due += proposal.refund_due
            due += proposal.balance
            paid += proposal.paid
    return dict(
        base=base,
        pending=pending,
        due=due,
        paid=paid,
        approved=approved,
        overdue=overdue,
        refund_due=refund_due,
        total=base + approved,
    )
