from django import forms

from .models import Job, Payment, Proposal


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
        fields = ["name", "client", "base"]


class ExtraForm(BRForm):
    class Meta:
        model = Proposal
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
