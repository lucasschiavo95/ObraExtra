from functools import cached_property

from django import forms
from django.conf import settings
from django.utils import timezone

from ..models import Adjustment, Job, Proposal
from ..services.verification import verified
from .base import BRForm, CurrencyField
from .media import PhotosField


class JobForm(BRForm):
    class Meta:
        model = Job
        field_classes = {"base": CurrencyField}
        fields = ["name", "client", "base"]


class ProposalForm(BRForm):
    business_name = forms.CharField(
        label="Seu nome ou empresa (opcional)",
        max_length=100,
        required=False,
        help_text="Ao emitir, este nome ficará salvo no seu perfil e aparecerá nas propostas.",
        widget=forms.TextInput(attrs={"autocomplete": "organization"}),
    )

    def __init__(self, *args, owner, profile, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner
        if profile is not None:
            self.fields.pop("business_name")

    @cached_property
    def email_verified(self):
        return verified(self.owner)

    def clean_client_email(self):
        email = self.cleaned_data["client_email"]
        if not email:
            return email
        if not self.email_verified:
            raise forms.ValidationError("Primeiro verifique seu e-mail em Minha conta.")
        if settings.EMAIL_BACKEND.endswith("dummy.EmailBackend"):
            raise forms.ValidationError("Envio de e-mail indisponível.")
        return email

    photos = PhotosField(
        label="Fotos do serviço (opcional)",
        required=False,
        help_text="Até quatro imagens JPEG, PNG ou WebP de 5 MB cada. Visíveis para quem receber o link.",
    )
    drop_photos = forms.BooleanField(
        label="Remover as fotos anteriores", required=False
    )

    class Meta:
        model = Proposal
        field_classes = {"labor": CurrencyField, "materials": CurrencyField}
        fields = [
            "title",
            "description",
            "labor",
            "materials",
            "reason",
            "duration",
            "included",
            "excluded",
            "terms",
            "valid_until",
            "first_due",
            "parts",
            "client_email",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "valid_until": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "first_due": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "parts": forms.NumberInput(attrs={"min": 1, "max": 36}),
        }

    def clean_parts(self):
        parts = self.cleaned_data.get("parts")
        if parts is None:
            return 1
        if not 1 <= parts <= 36:
            raise forms.ValidationError("Escolha de 1 a 36 parcelas.")
        return parts

    def clean_valid_until(self):
        date = self.cleaned_data.get("valid_until")
        if date and date < timezone.localdate():
            raise forms.ValidationError("Escolha hoje ou uma data futura.")
        return date

    def clean_first_due(self):
        date = self.cleaned_data.get("first_due")
        if date and date.year > 9996:
            raise forms.ValidationError("Data fora do intervalo.")
        return date

    def clean(self):
        data = super().clean()
        count = data.get("parts", 1)
        if count > 1 and not data.get("first_due"):
            self.add_error("first_due", "Informe quando vence a primeira parcela.")
        if (
            "labor" in data
            and "materials" in data
            and (data["labor"] + data["materials"]) * 100 < count
        ):
            self.add_error("parts", "Cada parcela precisa ter pelo menos um centavo.")
        if data.get("labor") == data.get("materials") == 0:
            raise forms.ValidationError("Informe um valor maior que zero.")
        return data


class DecisionForm(forms.Form):
    def __init__(self, *args, proposal, **kwargs):
        super().__init__(*args, **kwargs)
        self.change = proposal.pending_change
        if self.change:
            self.fields["action"].choices = [
                (Adjustment.Status.ACCEPTED, "Aceitar ajuste"),
                (Adjustment.Status.REFUSED, "Recusar ajuste"),
            ]
            self.fields.pop("note")
        if proposal.client_email:
            self.fields["code"].required = True
        else:
            self.fields.pop("code")

    signer = forms.CharField(label="Nome completo", max_length=120)
    code = forms.RegexField(
        r"^[0-9]{6}$",
        label="Código de seis dígitos",
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
                "maxlength": 6,
            }
        ),
    )
    note = forms.CharField(
        label="O que deseja mudar ou por que recusou?", required=False, max_length=500
    )
    action = forms.ChoiceField(
        choices=[
            (Proposal.Status.APPROVED, "Aprovar sem alterações"),
            (Proposal.Status.REVIEW, "Solicitar revisão"),
            (Proposal.Status.REFUSED, "Recusar"),
        ],
        widget=forms.HiddenInput,
    )

    def clean(self):
        data = super().clean()
        if self.change:
            if self.data.get("note", "").strip():
                raise forms.ValidationError(
                    "Uma resposta ao ajuste não pode conter ressalvas. Contate o prestador."
                )
            if self.data.get("change") != str(self.change.pk):
                raise forms.ValidationError(
                    "O ajuste mudou. Confira os valores e responda novamente."
                )
            return data
        if data.get("action") == Proposal.Status.APPROVED and data.get("note"):
            self.add_error(
                "note",
                "Para aprovar sem alterações, retire a observação. Se houver condições, solicite revisão.",
            )
        if data.get("action") == Proposal.Status.REVIEW and not data.get("note"):
            self.add_error("note", "Explique o que deve mudar.")
        return data


class AdjustmentForm(forms.Form):
    def __init__(self, *args, proposal, **kwargs):
        super().__init__(*args, **kwargs)
        self.proposal = proposal

    def clean_value(self):
        value = self.cleaned_data["value"]
        if value >= self.proposal.net_total:
            raise forms.ValidationError(
                "Informe um total menor que o atual ou zero para cancelar."
            )
        return value

    value = CurrencyField(
        label="Novo total (R$)",
        min_value=0,
        max_digits=13,
        decimal_places=2,
        localize=True,
        widget=forms.TextInput(attrs={"inputmode": "decimal"}),
    )
    reason = forms.CharField(
        label="Motivo e alterações combinadas",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
