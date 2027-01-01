from django import forms

from ..models import Payment
from .base import BRForm, CurrencyField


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


class VoidForm(forms.Form):
    reason = forms.CharField(
        label="Por que o lançamento está incorreto?", max_length=240, strip=True
    )
