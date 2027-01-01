import re

from django import forms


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
