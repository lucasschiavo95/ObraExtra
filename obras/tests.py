import uuid
from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Job, Proposal


class Workflow(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("ana")
        self.client.force_login(self.owner)
        self.job = Job.objects.create(
            owner=self.owner, name="Casa", base=1000, client="Luís"
        )
        self.url = f"/obra/{self.job.id}/"
        self.data = dict(
            title="Piso", description="Dois dias", labor="10,50", materials="20"
        )
        self.client.post(self.url + "novo/", self.data)
        self.x = Proposal.objects.get()
        self.detail = f"/adicional/{self.x.id}/"
        self.link = f"/p/{self.x.token}/"
        self.guest = Client()
        self.decision = dict(signer="Luís", action="Aprovado")

    def test_tenant(self):
        self.assertEqual(self.guest.get(self.detail).status_code, 302)
        self.client.force_login(User.objects.create_user("bia"))
        for url in [self.detail, self.url, self.url + "novo/", self.url + "arquivo/"]:
            self.assertEqual(self.client.post(url, self.data).status_code, 404)
        self.assertNotContains(self.client.get("/relatorio/"), "Piso")

    def test_public(self):
        self.assertContains(self.guest.get(self.link), "30,50")
        self.assertNotContains(self.guest.get(self.link), "1.000")
        self.guest.post(self.link, self.decision)
        self.guest.post(self.link, dict(signer="Outra", action="Recusado"))
        self.x.refresh_from_db()
        self.assertEqual(self.x.signer, "Luís")
        self.assertContains(self.client.get("/"), "1.030,50")
        self.client.post(self.detail, dict(action="revoke"))
        self.assertEqual(self.guest.get(self.link).status_code, 404)

    def test_revision(self):
        url = self.url + f"revisar/{self.x.id}/"
        self.client.post(url, self.data)
        self.guest.post(self.link, self.decision)
        self.x.refresh_from_db()
        self.assertEqual(self.x.status, "Substituído")
        self.assertEqual(self.client.post(url, self.data).status_code, 404)
        self.assertEqual(self.x.revision.status, "Pendente")

    def test_refusal(self):
        self.guest.post(
            self.link, dict(signer="Maria", action="Recusado", note="Rever prazo")
        )
        self.assertContains(self.client.get(self.detail), "Rever prazo")
        self.assertContains(self.client.get("/"), "1.000,00")

    def test_payments(self):
        payment = dict(action="pay", value="10,50", method="Pix", receipt=uuid.uuid4())
        self.client.post(self.detail, payment)
        self.assertFalse(self.x.payments.exists())
        self.guest.post(self.link, self.decision)
        self.client.post(self.detail, payment)
        self.client.post(self.detail, payment)
        self.assertEqual(self.x.balance, 20)
        payment.update(value="21", receipt=uuid.uuid4())
        self.assertContains(self.client.post(self.detail, payment), "ultrapassa")
        payment.update(value="20")
        self.client.post(self.detail, payment)
        self.x.refresh_from_db()
        self.assertEqual(self.x.label, "Recebido")
        self.assertContains(self.client.get("/relatorio/"), "30,50;30,50;0,00")

    def test_invalid(self):
        for v in ["-1", "0", "2,555", "NaN", "1000000000000"]:
            self.client.post(
                self.url + "novo/", dict(self.data, labor=v, materials="0")
            )
        self.assertEqual(Proposal.objects.count(), 1)
        self.guest.post(self.link, dict(signer="Manuel", action="Recebido"))
        self.assertContains(self.guest.get(self.link), "Pendente")

    def test_archive(self):
        self.client.post(self.url + "arquivo/")
        self.job.refresh_from_db()
        self.assertFalse(self.job.archived)
        self.client.post(self.detail, dict(action="cancel"))
        self.client.post(self.url + "arquivo/")
        self.assertNotContains(self.client.get("/"), "Piso")
        self.assertEqual(
            self.client.post(self.url + "novo/", self.data).status_code, 404
        )
        self.client.post(self.url + "arquivo/")
        self.assertContains(self.client.get("/"), "Piso")

    def test_csrf(self):
        browser = Client(enforce_csrf_checks=True)
        self.assertEqual(browser.post(self.link, self.decision).status_code, 403)
