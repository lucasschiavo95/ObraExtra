"""Testa a atualização da primeira versão e escritas paralelas em SQLite real."""

import os
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import django
from django.core.management import call_command
from django.db import connection, connections
from django.db.migrations.executor import MigrationExecutor
from django.test import Client


def parallel_posts(requests):
    barrier = threading.Barrier(len(requests), timeout=10)

    def post(args):
        client, url, data = args
        try:
            barrier.wait()
            return client.post(url, data, HTTP_HOST="localhost").status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=len(requests)) as pool:
        return sorted(pool.map(post, requests))


def verify():
    from django.contrib.auth.models import User

    from obras.models import Adjustment, Proposal

    call_command("migrate", "obras", "0001", verbosity=0)
    old = (
        MigrationExecutor(connection)
        .loader.project_state([("obras", "0001_initial")])
        .apps
    )
    owner = old.get_model("auth", "User").objects.create(username="teste", password="!")
    job = old.get_model("obras", "Job").objects.create(
        owner=owner, name="Casa", client="Maria", base=200
    )
    extra = old.get_model("obras", "Proposal").objects.create(
        job=job,
        title="Pintura",
        description="Parede",
        labor=60,
        materials=40,
        status="Aprovado",
    )
    old.get_model("obras", "Payment").objects.create(
        proposal=extra, receipt=uuid.uuid4(), method="Pix", value=20
    )
    call_command("migrate", verbosity=0)
    proposal = Proposal.objects.get(pk=extra.pk)
    assert (
        proposal.token == extra.token and proposal.balance == 80 and not proposal.issuer
    )
    owner = User.objects.get(pk=owner.pk)
    attempts = []
    for _ in range(2):
        client = Client()
        client.force_login(owner)
        attempts.append(
            (
                client,
                f"/adicional/{proposal.pk}/",
                dict(action="pay", method="Pix", value="60", receipt=uuid.uuid4()),
            )
        )
    assert parallel_posts(attempts) == [200, 302]
    assert proposal.balance == 20
    change = Adjustment.objects.create(
        proposal=proposal,
        original=100,
        value=0,
        reason="Cancelamento",
        status=Adjustment.Status.ACCEPTED,
    )
    refunds = [
        (client, url, dict(action="refund", change=change.pk, amount="80.00"))
        for client, url, _ in attempts
    ]
    assert parallel_posts(refunds) == [302, 302]
    assert proposal.refunds.get().value == 80 and proposal.paid == 0
    pending = Proposal.objects.create(
        job_id=job.pk, title="Outro", labor=15, materials=0
    )
    decisions = [
        (Client(), f"/p/{pending.token}/", dict(action=action, signer=action))
        for action in ("Aprovado", "Recusado")
    ]
    assert parallel_posts(decisions) == [200, 302]
    pending.refresh_from_db()
    assert pending.status == pending.signer and pending.status in {
        "Aprovado",
        "Recusado",
    }
    print(
        "Migração, recebimentos e devoluções concorrentes e decisão única verificados."
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ["DB_PATH"] = str(Path(folder) / "upgrade.sqlite3")
        os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.development"
        django.setup()
        try:
            verify()
        finally:
            connections.close_all()
