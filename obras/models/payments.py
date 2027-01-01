from django.db import models

from .proposals import Proposal, amount


class Payment(models.Model):
    proposal = models.ForeignKey(
        Proposal,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Proposta",
    )
    value = amount("Valor recebido (R$)", "0.01")
    method = models.CharField(
        "Forma de pagamento",
        max_length=30,
        choices=[
            (x, x) for x in ["Pix", "Dinheiro", "Cartão", "Transferência", "Outro"]
        ],
    )
    created = models.DateTimeField("Data de registro", auto_now_add=True)
    receipt = models.UUIDField(unique=True)
    voided_at = models.DateTimeField("Anulado em", null=True, editable=False)
    void_reason = models.CharField(
        "Motivo da anulação", max_length=240, blank=True, editable=False
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(value__gt=0), name="positive_payment"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(voided_at__isnull=True, void_reason="")
                    | (models.Q(voided_at__isnull=False) & ~models.Q(void_reason=""))
                ),
                name="payment_void_has_reason",
            ),
        ]
        ordering = ["created", "pk"]
        verbose_name = "recebimento"
        verbose_name_plural = "recebimentos"

    def __str__(self):
        return f"Recebimento #{self.pk} da proposta #{self.proposal_id}"


class Refund(models.Model):
    proposal = models.ForeignKey(
        Proposal, related_name="refunds", on_delete=models.PROTECT
    )
    value = models.DecimalField(max_digits=13, decimal_places=2)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(value__gt=0), name="positive_refund"
            )
        ]

    def __str__(self):
        return f"Devolução #{self.pk} da proposta #{self.proposal_id}"
