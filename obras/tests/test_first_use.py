import re

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from ..models import BusinessProfile, Job, Proposal
from ..services.verification import verified


class FirstUseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lia", email="lia@example.org")
        self.client.force_login(self.user)
        self.job = Job.objects.create(
            owner=self.user, name="Casa", client="Eva", base=1500
        )
        self.new = reverse("new_extra", args=[self.job.pk])
        self.data = dict(
            title="Piso",
            description="Cozinha",
            labor="100",
            materials="150",
            business_name="Lia Reformas",
        )

    def test_name_only_saved_on_issue_and_never_overwrites_profile(self):
        invalid = self.client.post(
            self.new, {**self.data, "labor": "0", "materials": "0"}
        )
        self.assertContains(invalid, 'value="Lia Reformas"')
        self.assertFalse(BusinessProfile.objects.exists())
        self.assertFalse(Proposal.objects.exists())
        self.client.post(self.new, self.data)
        self.assertEqual(Proposal.objects.get().issuer, "Lia Reformas")
        self.assertNotContains(self.client.get(self.new), 'id="id_business_name"')
        self.client.post(self.new, {**self.data, "business_name": "Outro nome"})
        self.assertEqual(BusinessProfile.objects.get().name, "Lia Reformas")
        self.assertEqual(Proposal.objects.latest("pk").issuer, "Lia Reformas")

    def test_blank_name_never_publishes_account_details(self):
        self.client.post(self.new, {**self.data, "business_name": "  "})
        self.assertFalse(BusinessProfile.objects.exists())
        proposal = Proposal.objects.get()
        self.assertFalse(proposal.issuer)
        self.assertNotContains(
            Client().get(reverse("public", args=[proposal.token])), self.user.email
        )

    def test_preview_is_private_and_rejects_decisions(self):
        self.client.post(self.new, self.data)
        proposal = Proposal.objects.get()
        url = reverse("preview", args=[proposal.pk])
        self.assertContains(self.client.get(url), "<fieldset disabled")
        self.assertEqual(Client().get(url).status_code, 302)
        other = Client()
        other.force_login(User.objects.create_user("carlos"))
        self.assertEqual(other.get(url).status_code, 404)
        response = dict(action="Aprovado", signer="Eva")
        self.assertEqual(self.client.post(url, response).status_code, 405)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, Proposal.Status.PENDING)
        self.assertEqual(
            Client()
            .post(reverse("public", args=[proposal.token]), response)
            .status_code,
            302,
        )
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, Proposal.Status.APPROVED)

    def test_code_resend_keeps_first_visit_and_does_not_redirect_outside(self):
        url = reverse("verify_email") + "?origem=inicio"
        with self.captureOnCommitCallbacks(execute=True):
            result = self.client.post(url, {"action": "request"})
        self.assertRedirects(result, url)
        code = re.search(r"confirmação: (\d{6})", mail.outbox[-1].body).group(1)
        result = self.client.post(url, {"code": code})
        self.assertRedirects(result, reverse("dashboard"))
        self.assertTrue(verified(self.user))
        response = self.client.post(
            reverse("verify_email") + "?origem=https://example.org/", {"code": code}
        )
        self.assertRedirects(response, reverse("profile"))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.dummy.EmailBackend")
    def test_signup_can_start_with_no_mail_service(self):
        client = Client()
        response = client.post(
            reverse("signup"),
            dict(
                username="novo",
                email="novo@example.org",
                password1="Muda!Oferta-823",
                password2="Muda!Oferta-823",
            ),
            follow=True,
        )
        self.assertContains(response, "Envio indisponível")
        self.assertNotContains(response, "Enviamos um código")
        self.assertContains(response, "Cadastrar obra")
        self.assertEqual(client.get(reverse("new_job")).status_code, 200)
