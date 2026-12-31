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


class Job(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField("Nome da obra", max_length=100)
    client = models.CharField("Cliente", max_length=100)
    base = amount("Contrato original (R$)")
    archived = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Proposal(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="extras")
    title = models.CharField("Serviço", max_length=120)
    description = models.TextField("Escopo, prazo e condições", max_length=2000)
    labor = amount("Mão de obra (R$)")
    materials = amount("Materiais (R$)")
    created = models.DateTimeField(auto_now_add=True)
    token = models.CharField(max_length=64, default=token, unique=True)
    status = models.CharField(max_length=15, default="Pendente")
    signer = models.CharField(max_length=120, blank=True)
    note = models.TextField(blank=True)
    decided = models.DateTimeField(null=True)
    previous = models.OneToOneField(
        "self", null=True, on_delete=models.PROTECT, related_name="revision"
    )

    @property
    def total(self):
        return self.labor + self.materials

    @property
    def paid(self):
        return sum(p.value for p in self.payments.all())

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
        Proposal, on_delete=models.CASCADE, related_name="payments"
    )
    value = amount("Valor recebido (R$)", "0.01")
    method = models.CharField(
        "Forma de pagamento",
        max_length=30,
        choices=[
            (x, x) for x in ["Pix", "Dinheiro", "Cartão", "Transferência", "Outro"]
        ],
    )
    created = models.DateTimeField(auto_now_add=True)
    receipt = models.UUIDField(unique=True)
