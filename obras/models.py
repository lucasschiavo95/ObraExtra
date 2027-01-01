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


class BusinessProfile(models.Model):
    logo_data = models.BinaryField(null=True)
    pix_key = models.CharField("Chave Pix", max_length=77, blank=True)
    pix_city = models.CharField("Cidade do recebedor", max_length=40, blank=True)

    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="business"
    )
    name = models.CharField("Nome profissional ou empresa", max_length=100)
    contact = models.CharField(
        "Contato comercial (opcional)", max_length=120, blank=True
    )


class Job(models.Model):
    class Meta:
        verbose_name = "obra"
        verbose_name_plural = "obras"

    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, verbose_name="Profissional"
    )
    name = models.CharField("Nome da obra", max_length=100)
    client = models.CharField("Cliente", max_length=100)
    base = amount("Contrato original (R$)")
    archived = models.BooleanField("Arquivada", default=False)

    def __str__(self):
        return self.name


class Proposal(models.Model):
    pix_key = models.CharField("Chave Pix", max_length=77, blank=True)
    pix_city = models.CharField("Cidade do recebedor", max_length=40, blank=True)

    class Meta:
        verbose_name = "proposta"
        verbose_name_plural = "propostas"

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
    status = models.CharField("Situação", max_length=15, default="Pendente")
    signer = models.CharField(max_length=120, blank=True)
    note = models.TextField(blank=True)
    decided = models.DateTimeField("Decisão", null=True)
    previous = models.OneToOneField(
        "self", null=True, on_delete=models.PROTECT, related_name="revision"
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
        return [a for a in self.adjustments.all() if a.status == "Aceito"]

    @property
    def last_accepted(self):
        accepted = self.accepted
        return accepted[-1] if accepted else None

    @property
    def pending_change(self):
        return next((a for a in self.adjustments.all() if a.status == "Pendente"), None)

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
        if self.status != "Aprovado":
            return 0
        return sum(part.remaining for part in self.schedule if part.late)

    @property
    def expired(self):
        return (
            self.status == "Pendente"
            and self.valid_until
            and self.valid_until < timezone.localdate()
        )

    @property
    def label(self):
        if self.expired:
            return "Expirado"
        if self.refund_due:
            return "A devolver"
        if self.status == "Aprovado" and not self.net_total:
            return "Cancelado"
        if self.status == "Aprovado" and not self.balance:
            return "Recebido"
        return self.status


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


class Subscription(models.Model):
    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="subscription"
    )
    customer = models.CharField(max_length=100, unique=True, null=True)
    remote_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=32, default="free")
    valid_until = models.DateTimeField(null=True)
    ending = models.BooleanField(default=False)

    @property
    def active(self):
        from django.utils import timezone

        return bool(
            self.status in ("active", "trialing")
            and self.valid_until
            and self.valid_until > timezone.now()
        )


class Adjustment(models.Model):
    proposal = models.ForeignKey(
        Proposal, related_name="adjustments", on_delete=models.PROTECT
    )
    original = models.DecimalField(max_digits=13, decimal_places=2)
    value = models.DecimalField("Novo total (R$)", max_digits=13, decimal_places=2)
    reason = models.CharField("Motivo e alterações combinadas", max_length=500)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, default="Pendente")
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


class EmailVerification(models.Model):
    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="verification"
    )
    address = models.EmailField()
    verified = models.DateTimeField(auto_now=True)


class EmailCode(models.Model):
    destination = models.CharField(unique=True, max_length=64)
    purpose = models.CharField(max_length=64)
    digest = models.CharField(max_length=64)
    sent = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
