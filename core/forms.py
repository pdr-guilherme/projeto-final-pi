from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from core.models import Artista, Avaliacao, Genero, Gravadora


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


class GeneroForm(forms.ModelForm):
    class Meta:
        model = Genero
        fields = ["nome"]
        error_messages = {
            "nome": {"unique": "Já existe um gênero com esse nome."},
        }

    def clean_nome(self):
        nome = self.cleaned_data["nome"]
        existe = (
            Genero.objects.filter(nome__iexact=nome)
            .exclude(pk=self.instance.pk)
            .exists()
        )
        if existe:
            raise forms.ValidationError("Já existe um gênero com esse nome.")
        return nome


class AvaliacaoForm(forms.ModelForm):
    class Meta:
        model = Avaliacao
        fields = ["nota", "texto"]
        labels = {"nota": "Nota (1 a 10)", "texto": "Comentário"}
        help_texts = {"nota": "Equivale a 0,5 até 5 estrelas."}
        widgets = {
            "nota": forms.NumberInput(attrs={"min": 1, "max": 10}),
            "texto": forms.Textarea(attrs={"rows": 5}),
        }
