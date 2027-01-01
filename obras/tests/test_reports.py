import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from ..models import Adjustment, Job, Payment, Proposal, Refund
from ..queries import financial_rows
from ..services.reports import financial_summary
from ..views.reports import csv_response


class ReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("obras")
        cls.job = Job.objects.create(
            owner=cls.owner, name="Casa", client="Ana", base=1000
        )

    def add_proposal(self):
        extra = Proposal.objects.create(
            job=self.job,
            title="Pintura",
            labor=70,
            materials=30,
            status=Proposal.Status.APPROVED,
            first_due=timezone.localdate() - timedelta(days=1),
            client_email="cliente@example.org",
            confirmation="comprovante privado",
        )
        Payment.objects.create(
            proposal=extra, value=90, method="Pix", receipt=uuid.uuid4()
        )
        Adjustment.objects.create(
            proposal=extra,
            original=100,
            value=80,
            reason="Menos área",
            status=Adjustment.Status.ACCEPTED,
        )
        Refund.objects.create(proposal=extra, value=10)

    def test_queries_do_not_grow_with_proposal_count(self):
        for size in (1, 25):
            for _ in range(size - Proposal.objects.count()):
                self.add_proposal()
            with self.subTest(size=size), self.assertNumQueries(4):
                rows = financial_rows(Job.objects.filter(owner=self.owner))
                totals = financial_summary(rows, self.job.base)
                csv = csv_response(rows).content.decode("utf-8-sig")
                self.assertEqual(len(rows), size)
                self.assertTrue(
                    {"confirmation", "token", "pix_key", "client_email"}
                    <= rows[0].get_deferred_fields()
                )
                self.assertEqual(totals["total"], 1000 + 80 * size)
                self.assertEqual(totals["paid"], 80 * size)
                self.assertEqual(
                    (totals["overdue"], totals["due"], totals["refund_due"]), (0, 0, 0)
                )
                self.assertEqual(
                    csv.count("Recebido;80,00;80,00;0,00;0,00;0,00;100,00;10,00"), size
                )
                self.assertNotIn("cliente@example.org", csv)

    def test_archive_depends_on_open_obligations(self):
        extra = Proposal.objects.create(
            job=self.job, title="Piso", labor=50, materials=0
        )
        self.assertTrue(extra.blocks_archive)
        extra.valid_until = timezone.localdate() - timedelta(days=1)
        self.assertFalse(extra.blocks_archive)
        extra.status = Proposal.Status.APPROVED
        self.assertTrue(extra.blocks_archive)
        Payment.objects.create(
            proposal=extra, value=50, method="Pix", receipt=uuid.uuid4()
        )
        self.assertFalse(extra.blocks_archive)
        Adjustment.objects.create(
            proposal=extra, original=50, value=0, reason="Cancelamento"
        )
        self.assertTrue(extra.blocks_archive)
