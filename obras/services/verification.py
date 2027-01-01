"""Códigos de uso único. Nenhum código em claro é salvo no banco."""

import secrets
from datetime import timedelta
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from ..models import EmailCode, EmailVerification


def verified(user):
    return bool(
        user.email
        and EmailVerification.objects.filter(owner=user, address=user.email).exists()
    )


def account_scope(user):
    return f"account:{user.pk}:{user.password}"


@transaction.atomic
def change_address(user, address):
    """Invalida a verificação e o código do endereço anterior na mesma transação."""
    EmailVerification.objects.filter(owner=user).delete()
    EmailCode.objects.filter(purpose=digest(account_scope(user))).delete()
    user.email = address
    user.save(update_fields=["email"])


def decision_scope(proposal):
    change = proposal.pending_change
    return f"proposal:{proposal.token}:{change.pk if change else 0}"


def digest(value):
    return salted_hmac("obras.email", value, algorithm="sha256").hexdigest()


def send_code(address, scope, subject):
    if not address or settings.EMAIL_BACKEND.endswith("dummy.EmailBackend"):
        return "Envio indisponível. Confira o e-mail e a configuração do serviço."
    now = timezone.now()
    key = digest(address.casefold())
    code = f"{secrets.randbelow(1000000):06}"
    with transaction.atomic():
        EmailCode.objects.filter(sent__lt=now - timedelta(minutes=10)).delete()
        if EmailCode.objects.filter(
            destination=key, sent__gt=now - timedelta(minutes=1)
        ).exists():
            return "Aguarde um minuto antes de pedir outro código."
        row, _ = EmailCode.objects.update_or_create(
            destination=key,
            defaults={
                "purpose": digest(scope),
                "digest": digest(scope + ":" + code),
                "attempts": 0,
                "sent": now,
            },
        )
    body = f"{subject}\n\nCódigo de confirmação: {code}\nVálido por 10 minutos. Use somente no ObraExtra. Não compartilhe. Se não solicitou, ignore este e-mail."
    try:
        if send_mail(subject, body, None, [address]):
            return ""
    except (SMTPException, OSError):
        pass
    EmailCode.objects.filter(pk=row.pk, digest=row.digest).delete()
    return "Não foi possível enviar. Tente de novo em alguns minutos."


@transaction.atomic
def consume(address, scope, code):
    row = EmailCode.objects.filter(
        destination=digest(address.casefold()),
        purpose=digest(scope),
        attempts__lt=5,
        sent__gt=timezone.now() - timedelta(minutes=10),
    ).first()
    if not row:
        return False
    if constant_time_compare(row.digest, digest(scope + ":" + code)):
        row.delete()
        return True
    row.attempts += 1
    row.save(update_fields=["attempts"])
    return False
