from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from core.models import Artista, Gravadora


class CadastroForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class ArtistaForm(forms.ModelForm):
    class Meta:
        model = Artista
        fields = ["nome", "pais", "ano_formacao", "bio", "foto"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 5}),
        }


class GravadoraForm(forms.ModelForm):
    class Meta:
        model = Gravadora
        fields = ["nome", "pais", "ano_formacao"]
