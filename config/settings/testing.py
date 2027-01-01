"""Banco em arquivo para que requisições simultâneas usem conexões distintas."""

import tempfile
from pathlib import Path

from .development import *  # noqa: F403
from .development import DATABASES

_test_dir = tempfile.TemporaryDirectory(prefix="obraextra-tests-")
DATABASES["default"]["TEST"] = {"NAME": str(Path(_test_dir.name) / "test.sqlite3")}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
STRIPE_SECRET_KEY = STRIPE_WEBHOOK_SECRET = STRIPE_PRICE_ID = ""

# Use os arquivos de origem via finders, mesmo após collectstatic em outra versão.
STATIC_ROOT = None
