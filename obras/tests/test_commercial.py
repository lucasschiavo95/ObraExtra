import hashlib
import hmac
import json
import re
import time
from types import SimpleNamespace as Obj
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from ..models import Job, Payment, Proposal, Subscription
from ..services.pix import payload
from .helpers import photo


class CommercialTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ana", email="ana@example.org")
        self.client.force_login(self.user)
        self.guest = Client()
        self.job = Job.objects.create(
            owner=self.user, name="Casa", base=1500, client="Clara"
        )
        self.data = dict(
            title="Piso", labor="15,20", materials="10", description="Cozinha"
        )
        self.url = reverse("new_extra", args=[self.job.pk])
        self.profile = dict(
            name="Solução Construções", pix_city="São Paulo", pix_key="pix@example.org"
        )

    def issue(self):
        self.client.post("/conta/", dict(self.profile, logo=photo()))
        response = self.client.post(
            self.url, dict(self.data, photos=[photo(), photo()])
        )
        self.assertEqual(response.status_code, 302)
        self.x = Proposal.objects.get()
        self.link = reverse("public", args=[self.x.token])

    def test_landing_and_private_panel(self):
        self.assertContains(self.guest.get("/"), "Começar grátis")
        self.assertNotContains(self.guest.get("/"), "Clara")
        self.assertContains(self.client.get("/"), "Visão geral")

    def test_private_media_and_rotation(self):
        self.issue()
        self.assertEqual(self.x.images.count(), 3)
        self.assertEqual(self.guest.get("/conta/logo/").status_code, 302)
        self.assertContains(self.guest.get(self.link), "Foto 2 do serviço")
        for index in range(3):
            img = self.guest.get(self.link + f"imagem/{index}/")
            self.assertEqual(img["Content-Type"], "image/jpeg")
            self.assertIn("no-store", img["Cache-Control"])
        self.client.post(reverse("detail", args=[self.x.id]), {"action": "revoke"})
        self.assertEqual(self.guest.get(self.link + "imagem/1/").status_code, 404)

    def test_revision_preserves_photos_and_original_logo(self):
        self.issue()
        self.client.post("/conta/", dict(self.profile, remove_logo="on"))
        self.client.post(reverse("revise", args=[self.job.pk, self.x.pk]), self.data)
        self.assertEqual(self.x.revision.images.count(), 2)
        self.assertEqual(self.x.images.count(), 3)

    def test_reject_invalid_images(self):
        for uploads in [
            [SimpleUploadedFile("fake.png", b"<html>")],
            [photo() for _ in range(5)],
        ]:
            response = self.client.post(self.url, dict(self.data, photos=uploads))
            self.assertIn("photos", response.context["form"].errors)
            self.assertFalse(Proposal.objects.exists())

    def test_pix_follows_balance(self):
        self.issue()
        self.assertFalse(payload(self.x))
        self.guest.post(self.link, dict(action="Aprovado", signer="Clara"))
        self.x.refresh_from_db()
        code = payload(self.x)
        self.assertTrue(code.startswith("000201"))
        self.assertIn("540525.20", code)
        self.assertIn("SAO PAULO", code)
        self.assertIn("pix@example.org", code)
        self.assertContains(self.guest.get(self.link), "data:image/png;base64,")
        self.assertContains(self.guest.get(self.link), code)
        self.client.post(
            reverse("detail", args=[self.x.pk]),
            dict(
                action="pay",
                method="Pix",
                value="10",
                receipt="cd991036-65de-4469-b455-ff4461084a08",
            ),
        )
        self.assertIn("540515.20", payload(self.x))
        self.client.post(
            reverse("detail", args=[self.x.pk]),
            dict(
                action="pay",
                method="Pix",
                value="15,20",
                receipt="c978b41c-2447-4bbe-8030-95e014612cf0",
            ),
        )
        self.assertNotContains(self.guest.get(self.link), "Copiar código Pix")
        self.assertEqual(Payment.objects.count(), 2)

    def test_pending_adjustment_suspends_pix_and_receipts(self):
        self.issue()
        self.guest.post(self.link, dict(action="Aprovado", signer="Clara"))
        self.x.refresh_from_db()
        self.assertTrue(payload(self.x))
        self.client.post(
            reverse("adjust", args=[self.x.pk]), dict(value="20", reason="Desconto")
        )
        self.assertFalse(payload(self.x))
        response = self.guest.get(self.link)
        self.assertNotIn("pix", response.context)
        self.assertNotContains(response, "data:image/png;base64,")
        self.client.post(
            reverse("detail", args=[self.x.pk]),
            dict(
                action="pay",
                method="Pix",
                value="10",
                receipt="93d24bcc-6439-430f-a73f-f946e5649a46",
            ),
        )
        self.assertFalse(self.x.payments.exists())
        self.guest.post(
            self.link,
            dict(action="Aceito", signer="Clara", change=self.x.pending_change.pk),
        )
        self.assertIn("540520.00", payload(self.x))

    def test_profile_validates_key(self):
        response = self.client.post("/conta/", dict(self.profile, pix_key="???"))
        self.assertIn("pix_key", response.context["form"].errors)

    def test_recovery_token_is_single_use(self):
        self.user.set_password("old-Password!2026")
        self.user.save()
        cache.clear()
        self.guest.post("/recuperar/", {"email": "unknown@example.org"})
        self.assertEqual(len(mail.outbox), 0)
        self.guest.post("/recuperar/", {"email": self.user.email})
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(
            r"http://testserver(/recuperar/nova/\S+)", mail.outbox[0].body
        ).group(1)
        response = self.guest.get(link, follow=True)
        self.assertContains(response, "Salvar senha")
        pw = "Trem-novo!991++"
        response = self.guest.post(
            response.request["PATH_INFO"],
            dict(new_password1=pw, new_password2=pw),
            follow=True,
        )
        self.assertContains(response, "Senha atualizada")
        self.assertTrue(self.guest.login(username="ana", password=pw))
        self.assertContains(Client().get(link, follow=True), "expirou")

    def test_limits_and_history(self):
        self.client.post("/nova/", dict(name="Loja", client="Paulo", base=1000))
        self.assertRedirects(self.client.get("/nova/"), "/planos/")
        self.client.post(reverse("archive", args=[self.job.pk]))
        self.assertEqual(self.client.get("/nova/").status_code, 200)
        self.assertEqual(
            self.client.get(reverse("job", args=[self.job.pk])).status_code, 200
        )

    @override_settings(
        STRIPE_SECRET_KEY="", STRIPE_PRICE_ID="", STRIPE_WEBHOOK_SECRET=""
    )
    def test_no_credentials(self):
        self.assertRedirects(self.client.post("/planos/assinar/"), "/planos/")
        self.assertFalse(Subscription.objects.exists())


@override_settings(
    STRIPE_SECRET_KEY="sk_test_local",
    STRIPE_PRICE_ID="price_test",
    STRIPE_WEBHOOK_SECRET="whsec_local",
    PRO_CENTS=4990,
)
class BillingTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("maria")
        self.client.force_login(self.owner)
        self.account = Subscription.objects.create(
            owner=self.owner, customer="cus_test"
        )
        self.checkout = "/planos/assinar/"
        self.api = patch("obras.services.billing.api").start().return_value
        self.addCleanup(patch.stopall)
        self.api.prices.retrieve.return_value = Obj(
            id="price_test",
            currency="brl",
            active=True,
            unit_amount=4990,
            recurring=Obj(interval="month", interval_count=1, usage_type="licensed"),
        )
        self.api.subscriptions.list.return_value.auto_paging_iter.return_value = []
        self.api.checkout.sessions.list.return_value.data = []

    def test_checkout_and_portal(self):
        self.api.checkout.sessions.create.return_value.url = (
            "https://checkout.stripe.com/test"
        )
        response = self.client.post(self.checkout)
        self.assertEqual(response.url, "https://checkout.stripe.com/test")
        self.assertEqual(
            self.api.checkout.sessions.create.call_args.args[0]["mode"], "subscription"
        )
        self.api.billing_portal.sessions.create.return_value.url = (
            "https://billing.stripe.com/test"
        )
        response = self.client.post(self.checkout, {"portal": "1"})
        self.assertEqual(response.url, "https://billing.stripe.com/test")
        self.assertFalse(self.account.active)

    def test_wrong_price_stops_checkout(self):
        self.api.prices.retrieve.return_value.unit_amount = 5000
        self.assertRedirects(self.client.post(self.checkout), "/planos/")
        self.api.checkout.sessions.create.assert_not_called()

    def test_webhook_signature_activation_and_cancellation(self):
        now = int(time.time())
        data = json.dumps(
            {
                "object": "event",
                "id": "evt_test",
                "type": "customer.subscription.updated",
                "data": {"object": {"object": "subscription", "customer": "cus_test"}},
            }
        )
        url = reverse("stripe_webhook")
        self.assertEqual(
            self.client.post(url, data, content_type="application/json").status_code,
            400,
        )
        self.api.subscriptions.list.assert_not_called()
        signature = hmac.new(
            b"whsec_local", f"{now}.{data}".encode(), hashlib.sha256
        ).hexdigest()

        def send():
            response = Client(enforce_csrf_checks=True).post(
                url,
                data,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={now},v1={signature}",
            )
            self.assertEqual(response.status_code, 204)
            self.account.refresh_from_db()

        import stripe

        sub = stripe.Subscription.construct_from(
            dict(
                id="sub_test",
                object="subscription",
                customer="cus_test",
                status="active",
                created=now,
                cancel_at=None,
                cancel_at_period_end=False,
                items={
                    "object": "list",
                    "data": [
                        {
                            "object": "subscription_item",
                            "price": {"object": "price", "id": "price_test"},
                            "current_period_end": now + 3600,
                        }
                    ],
                },
            ),
            key="sk_test_local",
        )
        self.api.subscriptions.list.return_value.auto_paging_iter.return_value = [sub]
        send()
        send()
        self.assertTrue(self.account.active)
        for name in ["A", "B"]:
            Job.objects.create(owner=self.owner, name=name, client="Joana", base=1)
        self.assertEqual(self.client.get("/nova/").status_code, 200)
        self.api.subscriptions.list.return_value.auto_paging_iter.return_value = []
        send()
        self.assertFalse(self.account.active)
        self.assertRedirects(self.client.get("/nova/"), "/planos/")
