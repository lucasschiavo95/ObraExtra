"""Consultas das telas de proposta, painel e exportação."""

from django.db.models import Prefetch, Q

from .models import Adjustment, Payment, Proposal, Refund


def proposal_details():
    """A página só precisa saber se o comprovante está disponível."""
    return (
        Proposal.objects.select_related("job")
        .defer("confirmation")
        .annotate(has_proof=~Q(confirmation=""))
        .prefetch_related("payments", "adjustments", "refunds")
    )


def financial_rows(jobs):
    """Quatro consultas em lote, sem buscar imagens, comprovantes ou dados de acesso."""
    return (
        Proposal.objects.filter(job__in=jobs)
        .select_related("job")
        .only(
            "id",
            "job__name",
            "job__client",
            "title",
            "created",
            "status",
            "materials",
            "labor",
            "valid_until",
            "parts",
            "first_due",
        )
        .prefetch_related(
            Prefetch(
                "payments",
                queryset=Payment.objects.only(
                    "proposal_id", "value", "voided_at"
                ).order_by(),
            ),
            Prefetch("refunds", queryset=Refund.objects.only("proposal_id", "value")),
            Prefetch(
                "adjustments",
                queryset=Adjustment.objects.only("proposal_id", "status", "value"),
            ),
        )
        .order_by("-id")
    )
