"""BR Code estático por saldo. A confirmação bancária é manual."""

import base64
import binascii
import re
import unicodedata
from io import BytesIO

import qrcode
from django import forms
from django.core.validators import validate_email


def normalized_text(text, limit):
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub("[^A-Z0-9 ]", "", ascii_text.upper()).strip()[:limit].strip()


def clean_key(key):
    if not key:
        return ""
    if "@" in key:
        validate_email(key)
        if key.isascii():
            return key.lower()
    if re.fullmatch(r"\+[1-9][0-9]{7,14}|[0-9]{11}|[0-9]{14}", key):
        return key
    if re.fullmatch("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", key.lower()):
        return key.lower()
    raise forms.ValidationError(
        "Use e-mail, chave aleatória, telefone com +55 ou CPF/CNPJ sem pontuação."
    )


def field(tag, value):
    return f"{tag}{len(value):02d}{value}"


def payload(proposal):
    if not proposal.pix_key or proposal.status != "Aprovado" or proposal.balance <= 0:
        return ""
    account = field("00", "br.gov.bcb.pix") + field("01", proposal.pix_key)
    code = "".join(
        [
            field("00", "01"),
            field("26", account),
            field("52", "0000"),
            field("53", "986"),
            field("54", f"{proposal.balance:.2f}"),
            field("58", "BR"),
            field("59", normalized_text(proposal.issuer, 25)),
            field("60", normalized_text(proposal.pix_city, 15)),
            field("62", field("05", f"OE{proposal.pk}")),
            "6304",
        ]
    )
    return code + f"{binascii.crc_hqx(code.encode('ascii'), 0xFFFF):04X}"


def pix_context(proposal):
    code = payload(proposal)
    if not code:
        return {}
    stream = BytesIO()
    qrcode.make(code, box_size=6).save(stream, format="PNG")
    return {"pix": code, "qr": base64.b64encode(stream.getvalue()).decode("ascii")}
