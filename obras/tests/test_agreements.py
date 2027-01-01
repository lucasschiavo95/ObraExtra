import re
import uuid
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase
from django.utils import timezone

from ..models import EmailCode, EmailVerification, Job, Proposal
from ..services.verification import verified
from .helpers import photo


class Agreements(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("sol", email="sol@example.org")
        self.client.force_login(self.owner)
        self.guest = Client()
        self.job = Job.objects.create(
            owner=self.owner, name="Casa", client="Beatriz", base=1000
        )
        self.url = f"/obra/{self.job.id}/"
        self.data = dict(
            title="Pintura", description="Fachada", labor="300", materials="200"
        )
        self.yes = dict(signer="Beatriz", action="Aprovado")

    def issue(self, **kwargs):
        self.assertEqual(
            self.client.post(self.url + "novo/", dict(self.data, **kwargs)).status_code,
            302,
        )
        self.x = Proposal.objects.latest("pk")
        self.detail = f"/adicional/{self.x.pk}/"
        self.link = f"/p/{self.x.token}/"

    def pay(self, value):
        return self.client.post(
            self.detail,
            dict(action="pay", method="Pix", value=value, receipt=uuid.uuid4()),
        )

    def change(self, value):
        self.client.post(
            self.detail + "ajuste/", dict(reason="Menos área", value=value)
        )
        return {
            "action": "Aceito",
            "signer": "Beatriz",
            "change": self.x.pending_change.pk,
        }

    def test_conditional_approval_cannot_book_revenue(self):
        self.issue()
        note = "Aprovo apenas se reduzir o valor a R$ 200."
        self.assertContains(
            self.guest.post(self.link, dict(self.yes, note=note)), "retire a observação"
        )
        self.assertContains(
            self.guest.post(self.link, dict(self.yes, action="Revisão")), "Explique"
        )
        self.x.refresh_from_db()
        self.assertEqual(self.x.status, "Pendente")
        self.guest.post(self.link, dict(self.yes, action="Revisão", note=note))
        self.guest.post(self.link, self.yes)
        self.assertEqual(self.client.get("/").context["approved"], 0)
        url = self.url + f"revisar/{self.x.pk}/"
        self.assertContains(self.client.get(url), note)
        self.client.post(url, dict(self.data, labor=0))
        self.guest.post(f"/p/{self.x.revision.token}/", self.yes)
        self.assertEqual(self.client.get("/").context["approved"], 200)

    def test_proof_is_frozen_and_private(self):
        self.issue(photos=[photo()], reason="Chuva", included="Tinta", excluded="Porta")
        link = self.link + "comprovante/"
        self.assertEqual(self.guest.get(link).status_code, 404)
        self.guest.post(self.link, self.yes)
        original = self.guest.get(link)
        for text in [
            "Beatriz",
            "Chuva",
            "data:image/jpeg;base64",
            "500,00",
            "Tinta",
            "Porta",
        ]:
            self.assertContains(original, text)
        self.assertNotContains(original, self.x.token)
        self.pay(300)
        self.guest.post(self.link, self.change(200))
        self.job.name = "Outra"
        self.job.save()
        self.assertEqual(original.content, self.guest.get(link).content)
        self.client.post(self.detail, {"action": "revoke"})
        self.assertEqual(self.guest.get(link).status_code, 404)

    def test_expiry_and_validation(self):
        for invalid in [
            dict(parts=37),
            dict(parts=2),
            dict(valid_until="2000-02-01"),
            dict(first_due="2026-01-01", parts=3, labor="0,02", materials=0),
        ]:
            self.assertEqual(
                self.client.post(
                    self.url + "novo/", dict(self.data, **invalid)
                ).status_code,
                200,
            )
        self.assertFalse(Proposal.objects.exists())
        self.issue(valid_until=timezone.localdate())
        self.assertContains(self.guest.get(self.link), "Aprovar sem alterações")
        Proposal.objects.update(valid_until=timezone.localdate() - timedelta(days=1))
        self.assertContains(
            self.guest.post(self.link, self.yes), "Prazo de resposta encerrado"
        )
        self.assertEqual(self.client.get("/").context["pending"], 0)
        self.assertEqual(self.client.get("/").context["approved"], 0)

    def test_month_end_allocation_and_reminders(self):
        self.issue(first_due="2024-01-31", parts=3)
        self.guest.post(self.link, self.yes)
        self.pay("100,25")
        self.x.refresh_from_db()
        self.assertEqual(
            [p.due for p in self.x.schedule],
            [date(2024, 1, 31), date(2024, 2, 29), date(2024, 3, 31)],
        )
        self.assertEqual(
            [p.remaining for p in self.x.schedule],
            list(map(Decimal, ["66.42", "166.67", "166.66"])),
        )
        self.assertEqual(self.client.get("/").context["overdue"], Decimal("399.75"))
        self.assertContains(
            self.client.get(self.detail), "Lembrar pelo WhatsApp", count=3
        )
        self.assertNotContains(self.guest.get(self.link), "Lembrar pelo WhatsApp")
        self.guest.post(self.link, self.change(200))
        self.assertEqual(len(self.x.schedule), 2)
        self.assertEqual(self.x.overdue, Decimal("99.75"))

    def test_reduction_and_refund(self):
        self.issue()
        self.guest.post(self.link, self.yes)
        self.pay(300)
        change = self.change(200)
        self.pay(20)
        self.assertEqual(self.x.paid, 300)
        self.assertEqual(self.client.get("/").context["approved"], 500)
        self.guest.post(self.link, change)
        report = self.client.get("/").context
        self.assertEqual(
            (report["total"], report["refund_due"], report["due"], report["paid"]),
            (1200, 100, 0, 300),
        )
        self.client.post(self.url + "arquivo/")
        self.job.refresh_from_db()
        self.assertFalse(self.job.archived)
        self.assertContains(self.client.get(self.detail), "Registrar devolução")
        refund = dict(action="refund", amount="100.00", change=change["change"])
        self.client.post(self.detail, refund)
        self.client.post(self.detail, refund)
        self.assertEqual(self.x.refunds.count(), 1)
        self.assertEqual(self.x.paid, 200)
        self.client.post(
            self.detail + f"recebimento/{self.x.payments.get().pk}/anular/",
            dict(reason="erro"),
        )
        self.assertEqual(self.x.paid, 200)
        self.assertEqual(self.x.total, 500)
        self.assertEqual(self.x.net_total, 200)

    def test_no_unilateral_or_stale_cancellation(self):
        self.issue()
        self.guest.post(self.link, self.yes)
        first = self.change(0)
        self.client.post(self.detail, dict(action="withdraw", change=first["change"]))
        new = self.change(0)
        self.guest.post(self.link, first)
        self.guest.post(self.link, dict(new, note="se pagar"))
        self.assertEqual(self.x.net_total, 500)
        self.guest.post(self.link, dict(new, action="Rejeitado"))
        self.assertFalse(self.x.pending_change)
        self.guest.post(self.link, self.change(0))
        self.x.refresh_from_db()
        self.assertEqual(self.x.label, "Cancelado")
        self.assertEqual(self.x.status, "Aprovado")
        self.assertEqual(self.client.get("/").context["total"], 1000)
        self.assertNotContains(self.guest.get(self.link), "Pagamento concluído")

    def test_adjustment_authorization(self):
        self.issue()
        self.guest.post(self.link, self.yes)
        url = self.detail + "ajuste/"
        for value in ["-1", "500", "500,10"]:
            self.assertEqual(
                self.client.post(url, dict(reason="teste", value=value)).status_code,
                200,
            )
        self.client.force_login(User.objects.create_user("outra"))
        self.assertEqual(
            self.client.post(url, dict(reason="teste", value=0)).status_code, 404
        )
        self.assertFalse(self.x.pending_change)

    @staticmethod
    def code():
        return re.search(r"confirmação: (\d{6})", mail.outbox[-1].body).group(1)

    def secure(self):
        EmailVerification.objects.create(owner=self.owner, address=self.owner.email)
        self.issue(client_email="privado@example.org")
        self.guest.post(self.link + "codigo/")
        return self.code()

    def test_email_change_verifies_only_the_new_address(self):
        password = uuid.uuid4().hex
        self.owner.set_password(password)
        self.owner.save()
        self.client.force_login(self.owner)
        EmailVerification.objects.create(owner=self.owner, address=self.owner.email)
        data = dict(email=self.owner.email, password=password)
        self.client.post("/conta/email/", data)
        self.assertTrue(verified(self.owner))
        self.assertFalse(mail.outbox)
        data["email"] = "novo@example.org"
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post("/conta/email/", data)
        self.assertRedirects(response, "/conta/verificar/")
        self.owner.refresh_from_db()
        self.assertFalse(verified(self.owner))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [data["email"]])
        self.client.post("/conta/verificar/", {"code": self.code()})
        self.assertTrue(verified(self.owner))

    def test_email_and_client_code(self):
        email = "privado@example.org"
        self.assertContains(
            self.client.post(self.url + "novo/", dict(self.data, client_email=email)),
            "Primeiro verifique",
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/conta/verificar/", {"action": "request"})
        self.client.post("/conta/verificar/", {"code": self.code()})
        self.assertTrue(verified(self.owner))
        self.issue(client_email=email)
        self.assertNotContains(self.guest.get(self.link), email)
        self.guest.post(self.link, self.yes)
        self.guest.post(self.link + "codigo/")
        self.guest.post(self.link + "codigo/")
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[-1].to, [email])
        code = self.code()
        self.assertNotEqual(EmailCode.objects.get().digest, code)
        self.guest.post(self.link, dict(self.yes, code=code))
        self.assertContains(self.guest.get(self.link), "Código validado")
        change = self.change(0)
        self.guest.post(self.link, dict(change, code=code))
        self.assertEqual(self.x.net_total, 500)
        self.guest.post(self.link + "codigo/")
        self.guest.post(self.link, dict(change, code=self.code()))
        self.assertEqual(self.x.net_total, 0)

    def test_rotation_invalidates_code(self):
        code = self.secure()
        self.client.post(self.detail, {"action": "revoke"})
        self.x.refresh_from_db()
        self.guest.post(f"/p/{self.x.token}/", dict(self.yes, code=code))
        self.assertEqual(self.client.get("/").context["approved"], 0)

    def test_expired_code_and_attempts(self):
        code = self.secure()
        for _ in range(5):
            self.guest.post(
                self.link,
                dict(self.yes, code="000000" if code != "000000" else "999999"),
            )
        self.guest.post(self.link, dict(self.yes, code=code))
        self.assertEqual(self.client.get("/").context["approved"], 0)
        EmailCode.objects.update(
            sent=timezone.now() - timedelta(minutes=11), attempts=0
        )
        self.guest.post(self.link, dict(self.yes, code=code))
        self.assertEqual(self.client.get("/").context["approved"], 0)
