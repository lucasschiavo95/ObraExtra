"""Resposta pelo link privado e comprovante independente dos eventos financeiros."""

import base64

from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from ..forms import Decision
from ..models import Proposal
from ..pix import pix_context
from ..verification import consume, decision_scope, send_code
from .decorators import atomic_post
from .proposals import get_proposal


def can_decide(x):
    return not x.job.archived and (
        (x.status == "Pendente" and not x.expired) or x.pending_change is not None
    )


@require_POST
@never_cache
def request_code(request, code):
    x = get_proposal(token=code)
    if not x.client_email or not can_decide(x):
        raise Http404
    error = send_code(
        x.client_email, decision_scope(x), f"ObraExtra · Resposta à proposta #{x.pk}"
    )
    return redirect(
        reverse("public", args=[code])
        + ("?envio=erro" if error else "?envio=ok")
        + "#resposta"
    )


def freeze(x):
    assets = [
        {
            "position": image.position,
            "src": "data:image/jpeg;base64,"
            + base64.b64encode(image.data).decode("ascii"),
        }
        for image in x.images.all()
    ]
    return render_to_string(
        "confirmation.html", {"x": x, "images": assets, "proof": True}
    )


@never_cache
def confirmation(request, code):
    x = get_object_or_404(
        Proposal.objects.only("confirmation").exclude(confirmation=""), token=code
    )
    response = HttpResponse(x.confirmation)
    response["Content-Disposition"] = f'attachment; filename="proposta-{x.pk}.html"'
    response["Content-Security-Policy"] = (
        "default-src 'none'; img-src data:; style-src 'unsafe-inline'"
    )
    return response


def record(x, form):
    change = x.pending_change
    data = form.cleaned_data
    if change:
        if form.data.get("note", "").strip():
            form.add_error(
                None,
                "Uma resposta ao ajuste não pode conter ressalvas. Contate o prestador.",
            )
            return False
        if form.data.get("change") != str(change.pk):
            form.add_error(
                None, "O ajuste mudou. Confira os valores e responda novamente."
            )
            return False
    if x.client_email and not consume(
        x.client_email, decision_scope(x), data.get("code", "")
    ):
        form.add_error("code", "Código inválido ou expirado. Peça outro se necessário.")
        return False
    target = change or x
    target.signer = data["signer"]
    target.status = data["action"]
    target.decided = timezone.now()
    if change:
        change.save(update_fields=["signer", "status", "decided"])
    else:
        x.note = data["note"]
        if x.status == "Aprovado":
            x.confirmation = freeze(x)
        x.save(update_fields=["signer", "status", "decided", "note", "confirmation"])
    return True


@never_cache
@atomic_post
def public(request, code):
    x = get_proposal(token=code)
    form = Decision(request.POST if request.method == "POST" else None)
    if x.pending_change:
        form.fields["action"].choices = [
            ("Aceito", "Aceitar ajuste"),
            ("Rejeitado", "Recusar ajuste"),
        ]
        form.fields.pop("note")
    if x.client_email:
        form.fields["code"].required = True
    else:
        form.fields.pop("code")
    if can_decide(x) and form.is_valid() and record(x, form):
        return redirect("public", code)
    return TemplateResponse(
        request,
        "proposal.html",
        dict(
            x=x,
            form=form,
            public=True,
            can_decide=can_decide(x),
            images=x.images.only("position"),
            **({} if x.pending_change else pix_context(x)),
        ),
    )
