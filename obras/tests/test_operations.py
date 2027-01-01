import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from ..models import Job, Payment, Proposal


class OperationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("prestador", password="account-old-987")
        cls.job = Job.objects.create(
            owner=cls.owner, name="Apartamento", client="Maria", base=500
        )
        cls.x = Proposal.objects.create(
            job=cls.job,
            title="Pintura",
            labor=60,
            materials=40,
            status="Aprovado",
            description="Parede",
            decided=timezone.now(),
        )
        cls.paid = Payment.objects.create(
            proposal=cls.x, value=100, method="Pix", receipt=uuid.uuid4()
        )
        cls.void = reverse("void", args=[cls.x.pk, cls.paid.pk])
        cls.detail = reverse("detail", args=[cls.x.pk])
        cls.link = reverse("public", args=[cls.x.token])

    def setUp(self):
        self.client.force_login(self.owner)

    def test_cancelled_receipt_updates_all_balances(self):
        self.assertContains(self.client.get(self.link), "Pagamento concluído")
        self.client.post(self.void, {"reason": "Duplicado no caixa"})
        self.paid.refresh_from_db()
        self.assertIsNotNone(self.paid.voided_at)
        self.assertEqual(self.paid.value, 100)
        self.assertContains(self.client.get(self.detail), "Duplicado no caixa")
        self.assertNotContains(Client().get(self.link), "Duplicado no caixa")
        self.assertNotContains(Client().get(self.link), "Pagamento concluído")
        self.assertEqual(Client().get(self.link).context["x"].balance, 100)
        summary = self.client.get("/").context
        self.assertEqual(
            (summary["total"], summary["due"], summary["paid"]), (600, 100, 0)
        )
        self.assertContains(
            self.client.get("/relatorio/"), "Aprovado;100,00;0,00;100,00"
        )
        self.client.post(
            self.detail,
            dict(action="pay", receipt=uuid.uuid4(), method="Dinheiro", value="40,50"),
        )
        self.assertEqual(self.x.balance, Decimal("59.50"))

    def test_void_needs_a_reason_and_is_final(self):
        self.client.get(self.void)
        self.client.post(self.void, {"reason": "  "})
        self.assertEqual(self.x.balance, 0)
        self.client.post(self.void, {"reason": "Valor incorreto"})
        self.client.post(self.void, {"reason": "Outra razão"})
        self.paid.refresh_from_db()
        self.assertEqual(self.paid.void_reason, "Valor incorreto")

    def test_other_account_or_other_proposal_cannot_void(self):
        wrong_url = reverse("void", args=[self.x.pk + 1, self.paid.pk])
        self.assertEqual(
            self.client.post(wrong_url, {"reason": "Erro"}).status_code, 404
        )
        self.client.force_login(User.objects.create_user("outro"))
        self.assertEqual(
            self.client.post(self.void, {"reason": "Erro"}).status_code, 404
        )
        self.assertEqual(Client().post(self.void, {"reason": "Erro"}).status_code, 302)
        self.assertEqual(self.x.balance, 0)

    def test_archive_requires_reactivation_before_void(self):
        self.client.post(reverse("archive", args=[self.job.pk]))
        self.client.post(self.void, {"reason": "Erro"})
        self.assertEqual(self.x.balance, 0)
        self.client.post(reverse("archive", args=[self.job.pk]))
        self.client.post(self.void, {"reason": "Erro"})
        self.client.post(reverse("archive", args=[self.job.pk]))
        self.job.refresh_from_db()
        self.assertFalse(self.job.archived)

    def test_receipt_constraints(self):
        for invalid in [
            {"value": 0},
            {"void_reason": "Sem anulação"},
            {"voided_at": timezone.now()},
        ]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Payment.objects.filter(pk=self.paid.pk).update(**invalid)

    def test_profile_is_snapshotted_per_version(self):
        profile = reverse("profile")
        self.client.post(
            profile, {"name": "Sol Reformas", "contact": "obras@example.org"}
        )
        data = dict(title="Teto", description="Dois dias", labor=30, materials=0)
        self.client.post(reverse("new_extra", args=[self.job.pk]), data)
        first = Proposal.objects.get(title="Teto")
        self.client.post(
            profile, {"name": "Nova empresa", "contact": "outro@example.org"}
        )
        self.client.post(reverse("revise", args=[self.job.pk, first.pk]), data)
        public = Client().get(reverse("public", args=[first.token]))
        self.assertContains(public, "Sol Reformas")
        self.assertContains(public, "obras@example.org")
        self.assertNotContains(public, "Nova empresa")
        self.assertEqual(first.revision.issuer, "Nova empresa")
        self.assertNotContains(Client().get(self.link), "Sol Reformas")
        self.assertNotContains(Client().get(self.link), "Nova empresa")

    def test_password_change_keeps_login(self):
        url = reverse("password")
        password = "account-new-356"
        data = dict(new_password1=password, new_password2=password)
        self.assertEqual(
            self.client.post(url, dict(data, old_password="errada")).status_code, 200
        )
        response = self.client.post(url, dict(data, old_password="account-old-987"))
        self.assertRedirects(response, reverse("profile"))
        self.assertTrue(Client().login(username=self.owner.username, password=password))
        self.assertFalse(
            Client().login(username=self.owner.username, password="account-old-987")
        )

    def test_operations_blocked_even_for_staff(self):
        self.owner.is_staff = True
        self.owner.save()
        for url in ("/admin/", "/admin/obras/job/", "/admin/auth/user/"):
            self.assertEqual(self.client.get(url).status_code, 302)
            self.assertEqual(Client().get(url).status_code, 302)

    def test_operations_only_lists_selected_fields(self):
        self.owner.is_staff = self.owner.is_superuser = True
        self.owner.save()
        self.assertContains(self.client.get("/admin/"), "Consulta operacional")
        for url in (
            "/admin/obras/job/",
            "/admin/obras/proposal/",
            "/admin/obras/payment/",
            "/admin/auth/user/",
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            for private in (self.x.token, str(self.paid.receipt), self.owner.password):
                self.assertNotContains(response, private)
            self.assertEqual(self.client.get(url + "add/").status_code, 404)
            self.assertEqual(self.client.post(url + "1/change/", {}).status_code, 404)
