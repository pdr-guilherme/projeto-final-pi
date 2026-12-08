from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from core.models import Lancamento, Obra


class CadastroForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class LancamentoForm(forms.ModelForm):
    class Meta:
        model = Lancamento
        fields = ("obra", "formato", "gravadora", "data_lancamento", "capa")
        widgets = {
            "data_lancamento": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
        }


class ObraForm(forms.ModelForm):
    class Meta:
        model = Obra
        fields = ("titulo", "categoria", "ano_original", "capa", "artistas", "generos")
