import re

from django import forms

from .media import PhotosField, normalize
from .models import BusinessProfile, Job, Payment, Proposal
from .pix import clean_key, normalized_text


class CurrencyField(forms.DecimalField):
    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().removeprefix("R$").strip()
            if re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+,[0-9]{1,2}", value):
                value = value.replace(".", "")
            if value and not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", value):
                raise forms.ValidationError("Use um valor como 1.250,00 ou 1250.")
        return super().to_python(value)


class BRForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field, forms.DecimalField):
                field.localize = True
                field.widget = forms.TextInput(
                    attrs={"inputmode": "decimal", "placeholder": "0,00"}
                )
                field.widget.is_localized = True


class JobForm(BRForm):
    class Meta:
        model = Job
        field_classes = {"base": CurrencyField}
        fields = ["name", "client", "base"]


class ExtraForm(BRForm):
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
        fields = ["title", "description", "labor", "materials"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def clean(self):
        data = super().clean()
        if data.get("labor") == data.get("materials") == 0:
            raise forms.ValidationError("Informe um valor maior que zero.")
        return data


class PaymentForm(BRForm):
    def __init__(self, *args, proposal, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.proposal = proposal

    def clean_value(self):
        value = self.cleaned_data["value"]
        if value > self.instance.proposal.balance:
            raise forms.ValidationError("O valor ultrapassa o saldo.")
        return value

    receipt = forms.UUIDField(widget=forms.HiddenInput)

    class Meta:
        model = Payment
        field_classes = {"value": CurrencyField}
        fields = ["value", "method", "receipt"]


class Decision(forms.Form):
    signer = forms.CharField(label="Nome completo", max_length=120)
    note = forms.CharField(
        label="Observação ou alteração solicitada", required=False, max_length=500
    )
    action = forms.ChoiceField(
        choices=[("Aprovado", "Aprovar"), ("Recusado", "Recusar")],
        widget=forms.HiddenInput,
    )


class ProfileForm(forms.ModelForm):
    logo = forms.FileField(
        label="Logotipo (opcional)",
        required=False,
        help_text="JPEG, PNG ou WebP, até 5 MB.",
    )
    remove_logo = forms.BooleanField(label="Remover logotipo", required=False)

    def clean_logo(self):
        file = self.cleaned_data.get("logo")
        return normalize(file, logo=True) if file else None

    def clean_pix_key(self):
        return clean_key(self.cleaned_data["pix_key"])

    def clean(self):
        data = super().clean()
        if data.get("pix_key"):
            for key in ("name", "pix_city"):
                if not normalized_text(data.get(key, ""), 15):
                    self.add_error(
                        key, "Informe um texto com letras ou números para o Pix."
                    )
        return data

    class Meta:
        model = BusinessProfile
        fields = ["name", "contact", "pix_key", "pix_city"]


class VoidForm(forms.Form):
    reason = forms.CharField(
        label="Por que o lançamento está incorreto?", max_length=240, strip=True
    )
