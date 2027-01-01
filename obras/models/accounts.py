from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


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

    def __str__(self):
        return self.name


class Subscription(models.Model):
    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="subscription"
    )
    # Cada conta sem cadastro na Stripe precisa poder gravar NULL no índice único.
    customer = models.CharField(max_length=100, unique=True, null=True)  # noqa: DJ001
    remote_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=32, default="free")
    valid_until = models.DateTimeField(null=True)
    ending = models.BooleanField(default=False)

    def __str__(self):
        return f"Assinatura da conta #{self.owner_id}"

    @property
    def active(self):
        return bool(
            self.status in ("active", "trialing")
            and self.valid_until
            and self.valid_until > timezone.now()
        )


class EmailVerification(models.Model):
    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="verification"
    )
    address = models.EmailField()
    verified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Verificação da conta #{self.owner_id}"


class EmailCode(models.Model):
    destination = models.CharField(unique=True, max_length=64)
    purpose = models.CharField(max_length=64)
    digest = models.CharField(max_length=64)
    sent = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f"Código #{self.pk}"
