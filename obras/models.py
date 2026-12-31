import secrets
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models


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
    description = models.TextField("Escopo, prazo e condições", max_length=2000)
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
        return sum(
            (p.value for p in self.payments.all() if not p.voided_at), Decimal("0.00")
        )

    @property
    def balance(self):
        return self.total - self.paid

    @property
    def label(self):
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
