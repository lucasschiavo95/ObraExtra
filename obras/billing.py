"""Assinaturas da plataforma. Nenhuma cobrança da obra passa por aqui."""

import time
from datetime import datetime, timezone
from decimal import Decimal

import stripe
from django.conf import settings
from django.urls import reverse

from .models import Job, Subscription


def plans():
    return {
        "price": Decimal(settings.PRO_CENTS) / 100,
        "limit": settings.FREE_JOBS,
        "enabled": bool(
            settings.STRIPE_SECRET_KEY
            and settings.STRIPE_PRICE_ID
            and settings.STRIPE_WEBHOOK_SECRET
        ),
    }


def can_open(owner):
    account = Subscription.objects.filter(owner=owner).first()
    if account and account.active:
        return True
    return Job.objects.filter(owner=owner, archived=False).count() < settings.FREE_JOBS


def api():
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY, max_network_retries=1).v1


def synchronize(account):
    """Releia a Stripe para que eventos repetidos ou atrasados não reativem um plano antigo."""
    subscriptions = api().subscriptions.list(
        {"customer": account.customer, "status": "all", "limit": 100}
    )
    candidates = []
    for sub in subscriptions.auto_paging_iter():
        if sub.customer != account.customer or sub.status in (
            "canceled",
            "incomplete_expired",
        ):
            continue
        for item in sub["items"].data:
            if item.price.id == settings.STRIPE_PRICE_ID:
                candidates.append((sub, item))
    account.remote_id = ""
    account.status = "free"
    account.valid_until = None
    account.ending = False
    if candidates:
        sub, item = max(
            candidates,
            key=lambda pair: (
                pair[0].status in ("active", "trialing"),
                pair[0].created,
            ),
        )
        account.remote_id = sub.id
        account.status = sub.status
        account.ending = bool(sub.cancel_at_period_end or sub.cancel_at)
        end = item.current_period_end
        account.valid_until = datetime.fromtimestamp(
            min(end, sub.cancel_at or end), tz=timezone.utc
        )
    account.save(update_fields=["remote_id", "status", "ending", "valid_until"])


class InvalidPrice(Exception):
    pass


def start_checkout(request, account):
    client = api()
    price = client.prices.retrieve(settings.STRIPE_PRICE_ID)
    if not (
        price.active
        and price.currency == "brl"
        and price.unit_amount == settings.PRO_CENTS
        and price.recurring
        and price.recurring.interval == "month"
        and price.recurring.interval_count == 1
        and price.recurring.usage_type == "licensed"
    ):
        raise InvalidPrice
    if not account.customer:
        customer = client.customers.create(
            {"metadata": {"account": str(account.pk)}},
            options={"idempotency_key": f"oe-customer-{account.pk}"},
        )
        account.customer = customer.id
        account.save(update_fields=["customer"])
    synchronize(account)
    base = request.build_absolute_uri(reverse("plans"))
    if account.remote_id:
        return portal(request, account)
    # Reutiliza a sessão aberta em vez de criar duas assinaturas em abas distintas.
    sessions = client.checkout.sessions.list(
        {"customer": account.customer, "status": "open", "limit": 10}
    )
    for session in sessions.data:
        if (
            session.mode == "subscription"
            and session.client_reference_id == str(account.pk)
            and session.amount_total == settings.PRO_CENTS
            and session.currency == "brl"
        ):
            return session.url
    return client.checkout.sessions.create(
        {
            "customer": account.customer,
            "mode": "subscription",
            "client_reference_id": str(account.pk),
            "line_items": [{"price": price.id, "quantity": 1}],
            "success_url": base + "?retorno=1",
            "cancel_url": base,
        },
        options={
            "idempotency_key": f"oe-session-{account.pk}-{int(time.time() // 60)}"
        },
    ).url


def portal(request, account):
    return (
        api()
        .billing_portal.sessions.create(
            {
                "customer": account.customer,
                "return_url": request.build_absolute_uri(reverse("plans"))
                + "?retorno=1",
            }
        )
        .url
    )
