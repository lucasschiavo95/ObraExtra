from django import forms
from django.contrib.auth.forms import UserCreationForm

from ..models import BusinessProfile
from ..services.pix import clean_key, normalized_text
from .media import normalize


class Signup(UserCreationForm):
    email = forms.EmailField(
        label="E-mail para recuperação",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[
            "username"
        ].help_text = "Para entrar, use um nome sem espaços, como joao.reformas."
        self.fields[
            "password1"
        ].help_text = "Use pelo menos 8 caracteres. Evite senhas comuns, só números ou dados pessoais."
        self.fields["password2"].label = "Repita a senha"
        self.fields["password2"].help_text = ""

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


class RecoveryEmail(forms.Form):
    email = forms.EmailField(label="E-mail de recuperação", max_length=254)
    password = forms.CharField(
        label="Confirme sua senha atual", widget=forms.PasswordInput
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
