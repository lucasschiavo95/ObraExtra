"""Verificações locais e do GitHub Actions. Execute com python -m checks.verify."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args, **environment):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=ROOT, check=True, env={**os.environ, **environment})


def verify(*, webkit):
    python = sys.executable
    run(python, "-m", "ruff", "check", ".")
    run(python, "-m", "ruff", "format", "--check", ".")
    for script in sorted((ROOT / "static/js").rglob("*.js")):
        run("node", "--check", str(script.relative_to(ROOT)))
    run(python, "manage.py", "check")
    run(python, "manage.py", "makemigrations", "--dry-run", "--check")
    run(python, "-m", "checks.upgrade")
    run(
        python,
        "manage.py",
        "test",
        "obras",
        "checks.browser",
        "checks.test_backup",
        LAYOUT_BROWSER="chromium",
    )
    if webkit:
        run(
            python,
            "manage.py",
            "test",
            "checks.browser.BrowserWorkflow.test_responsive_layout",
            LAYOUT_BROWSER="webkit",
            SCREENSHOTS="",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--webkit", action="store_true", help="Repetir layout com WebKit"
    )
    try:
        verify(**vars(parser.parse_args()))
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
