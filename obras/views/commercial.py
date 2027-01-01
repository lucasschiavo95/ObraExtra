import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from ..models import Job, Subscription
from ..services import billing
from .reports import dashboard


def home(request):
    if request.user.is_authenticated:
        return dashboard(request)
    return render(
        request, "commercial/landing.html", dict(landing=True, **billing.plans())
    )


@login_required
@never_cache
def plans(request):
    account = Subscription.objects.filter(owner=request.user).first()
    config = billing.plans()
    if (
        config["enabled"]
        and account
        and account.customer
        and request.GET.get("retorno")
    ):
        try:
            billing.synchronize(account)
        except stripe.StripeError:
            messages.warning(
                request,
                "Aguardando atualização da Stripe. Confira novamente em alguns minutos.",
            )
    return render(
        request,
        "commercial/plans.html",
        dict(
            account=account,
            count=Job.objects.filter(owner=request.user, archived=False).count(),
            **config,
        ),
    )


@login_required
@require_POST
def checkout(request):
    if not billing.plans()["enabled"]:
        messages.info(request, "As assinaturas ainda não foram habilitadas.")
        return redirect("plans")
    account, _ = Subscription.objects.get_or_create(owner=request.user)
    try:
        if request.POST.get("portal") and account.customer:
            return redirect(billing.portal(request, account))
        return redirect(billing.start_checkout(request, account))
    except billing.InvalidPrice:
        messages.error(
            request,
            "O preço configurado não corresponde ao plano anunciado. Nenhuma cobrança foi iniciada.",
        )
    except stripe.StripeError:
        messages.error(
            request,
            "Não foi possível abrir a Stripe. Confira sua assinatura antes de tentar novamente.",
        )
    return redirect("plans")


@csrf_exempt
@require_POST
def webhook(request):
    if not billing.plans()["enabled"]:
        return HttpResponse(status=503)
    try:
        event = stripe.Webhook.construct_event(
            request.body,
            request.headers.get("Stripe-Signature", ""),
            settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)
    if event.type in {
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
        "invoice.paid",
        "invoice.payment_failed",
        "checkout.session.completed",
    }:
        customer = event.data.object.customer
        if customer:
            account = Subscription.objects.filter(customer=customer).first()
            if account:
                try:
                    billing.synchronize(account)
                except stripe.StripeError:
                    return HttpResponse(status=503)
    return HttpResponse(status=204)
