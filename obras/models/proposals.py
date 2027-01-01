import secrets
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from .schedule import installments


def token():
    return secrets.token_urlsafe(32)


def amount(label, minimum=0):
    return models.DecimalField(
        label,
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal(str(minimum)))],
    )


class Job(models.Model):
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, verbose_name="Profissional"
    )
    name = models.CharField("Nome da obra", max_length=100)
    client = models.CharField("Cliente", max_length=100)
    base = amount("Contrato original (R$)")
    archived = models.BooleanField("Arquivada", default=False)

    class Meta:
        verbose_name = "obra"
        verbose_name_plural = "obras"

    def __str__(self):
        return self.name


class Proposal(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pendente"
        APPROVED = "Aprovado"
        REFUSED = "Recusado"
        REVIEW = "Revisão"
        CANCELLED = "Cancelado"
        REPLACED = "Substituído"

    REVISABLE = (Status.PENDING, Status.REFUSED, Status.REVIEW)

    pix_key = models.CharField("Chave Pix", max_length=77, blank=True)
    pix_city = models.CharField("Cidade do recebedor", max_length=40, blank=True)

    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name="extras", verbose_name="Obra"
    )
    issuer = models.CharField("Prestador", max_length=100, blank=True)
    contact = models.CharField("Contato comercial", max_length=120, blank=True)
    title = models.CharField("Serviço", max_length=120)
    description = models.TextField("Descrição do serviço", max_length=2000)
    reason = models.CharField("Motivo do adicional", max_length=300, blank=True)
    duration = models.CharField("Prazo adicional", max_length=100, blank=True)
    included = models.CharField("Itens incluídos", max_length=500, blank=True)
    excluded = models.CharField("Itens excluídos", max_length=500, blank=True)
    terms = models.CharField("Condições de pagamento", max_length=300, blank=True)
    valid_until = models.DateField("Válida até", null=True, blank=True)
    first_due = models.DateField("Primeiro vencimento", null=True, blank=True)
    parts = models.PositiveSmallIntegerField("Parcelas mensais", default=1, blank=True)
    client_email = models.EmailField("E-mail do cliente para exigir código", blank=True)
    confirmation = models.TextField(blank=True, editable=False)
    labor = amount("Mão de obra (R$)")
    materials = amount("Materiais (R$)")
    created = models.DateTimeField("Data de registro", auto_now_add=True)
    token = models.CharField(max_length=64, default=token, unique=True)
    status = models.CharField("Situação", max_length=15, default=Status.PENDING)
    signer = models.CharField(max_length=120, blank=True)
    note = models.TextField(blank=True)
    decided = models.DateTimeField("Decisão", null=True)
    previous = models.OneToOneField(
        "self", null=True, on_delete=models.PROTECT, related_name="revision"
    )

    class Meta:
        verbose_name = "proposta"
        verbose_name_plural = "propostas"

    def __str__(self):
        return f"#{self.pk} · {self.title}"

    @property
    def can_decide(self):
        if self.job.archived:
            return False
        if self.status == self.Status.PENDING:
            return not self.expired
        return self.status == self.Status.APPROVED and self.pending_change is not None

    @property
    def can_collect(self):
        return (
            self.status == self.Status.APPROVED
            and not self.job.archived
            and not self.pending_change
            and self.balance > 0
        )

    @property
    def can_adjust(self):
        return (
            self.status == self.Status.APPROVED
            and not self.job.archived
            and not self.pending_change
            and not self.refund_due
            and self.net_total > 0
        )

    @property
    def blocks_archive(self):
        if self.status == self.Status.PENDING:
            return not self.expired
        return self.status == self.Status.APPROVED and (
            self.pending_change is not None or self.net_total != self.paid
        )

    @property
    def total(self):
        return self.labor + self.materials

    @property
    def paid(self):
        return (
            sum(
                (p.value for p in self.payments.all() if not p.voided_at),
                Decimal("0.00"),
            )
            - self.returned
        )

    @property
    def accepted(self):
        return [
            a for a in self.adjustments.all() if a.status == Adjustment.Status.ACCEPTED
        ]

    @property
    def last_accepted(self):
        accepted = self.accepted
        return accepted[-1] if accepted else None

    @property
    def pending_change(self):
        return next(
            (
                a
                for a in self.adjustments.all()
                if a.status == Adjustment.Status.PENDING
            ),
            None,
        )

    @property
    def net_total(self):
        change = self.last_accepted
        return change.value if change else self.total

    @property
    def returned(self):
        return sum((r.value for r in self.refunds.all()), Decimal("0.00"))

    @property
    def balance(self):
        return max(self.net_total - self.paid, 0)

    @property
    def refund_due(self):
        return max(self.paid - self.net_total, 0)

    @property
    def schedule(self):
        return installments(self)

    @property
    def overdue(self):
        if self.status != self.Status.APPROVED:
            return 0
        return sum(part.remaining for part in self.schedule if part.late)

    @property
    def expired(self):
        return (
            self.status == self.Status.PENDING
            and self.valid_until is not None
            and self.valid_until < timezone.localdate()
        )

    @property
    def label(self):
        if self.expired:
            return "Expirado"
        if self.refund_due:
            return "A devolver"
        if self.status == self.Status.APPROVED and not self.net_total:
            return "Cancelado"
        if self.status == self.Status.APPROVED and not self.balance:
            return "Recebido"
        return self.status


class ProposalImage(models.Model):
    proposal = models.ForeignKey(
        Proposal, related_name="images", on_delete=models.CASCADE
    )
    position = models.PositiveSmallIntegerField()
    data = models.BinaryField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["proposal", "position"], name="one_image_per_position"
            )
        ]

    def __str__(self):
        return f"Imagem {self.position} da proposta #{self.proposal_id}"


class Adjustment(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pendente"
        ACCEPTED = "Aceito"
        REFUSED = "Rejeitado"
        WITHDRAWN = "Retirado"

    proposal = models.ForeignKey(
        Proposal, related_name="adjustments", on_delete=models.PROTECT
    )
    original = models.DecimalField(max_digits=13, decimal_places=2)
    value = models.DecimalField("Novo total (R$)", max_digits=13, decimal_places=2)
    reason = models.CharField("Motivo e alterações combinadas", max_length=500)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, default=Status.PENDING)
    decided = models.DateTimeField(null=True)
    signer = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["proposal"],
                condition=models.Q(status="Pendente"),
                name="single_pending_change",
            ),
            models.CheckConstraint(
                condition=models.Q(value__gte=0, value__lt=models.F("original")),
                name="lower_total",
            ),
        ]

    def __str__(self):
        return f"Ajuste #{self.pk} da proposta #{self.proposal_id}"
