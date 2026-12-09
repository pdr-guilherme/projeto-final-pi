from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from core.models import Faixa, ItemAcervo, Lancamento, Obra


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


class BaseFaixaFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        numeros_vistos = set()
        for form in self.cleaned_data:
            if not form or form.get("DELETE"):
                continue
            numero = form.get("numero")
            if numero is not None:
                if numero in numeros_vistos:
                    raise ValidationError(
                        f"Já existe uma faixa com o número {numero} nesta obra."
                    )
                numeros_vistos.add(numero)


FaixaFormSet = inlineformset_factory(
    Obra,
    Faixa,
    formset=BaseFaixaFormSet,
    fields=("numero", "titulo", "duracao"),
    extra=1,
    can_delete=True,
)


class ItemAcervoForm(forms.ModelForm):
    class Meta:
        model = ItemAcervo
        fields = ("lancamento", "condicao", "adquirido_em", "observacoes")
        widgets = {
            "adquirido_em": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean(self):
        cleaned_data = super().clean()
        lancamento = cleaned_data.get("lancamento")
        if self.usuario and lancamento:
            qs = ItemAcervo.objects.filter(
                usuario=self.usuario,
                lancamento=lancamento,
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(
                    "Este lançamento já está cadastrado no seu acervo."
                )
        return cleaned_data
