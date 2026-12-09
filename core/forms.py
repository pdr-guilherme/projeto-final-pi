from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from core.models import Avaliacao, Faixa, ItemAcervo, Lancamento, Obra

from core.models import Artista, Avaliacao, Genero, Gravadora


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


class AvaliacaoForm(forms.ModelForm):
    NOTAS_CHOICES = [
        (i, f"{i / 2:g} estrela{'s' if i > 2 else ''}") for i in range(1, 11)
    ]

    nota = forms.TypedChoiceField(
        label="Nota",
        choices=NOTAS_CHOICES,
        coerce=int,
    )

    class Meta:
        model = Avaliacao
        fields = ("nota", "texto")
        widgets = {
            "texto": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Escreva sua opinião sobre a obra (opcional)...",
                }
            ),
        }


class ModeracaoAvaliacaoForm(forms.ModelForm):
    class Meta:
        model = Avaliacao
        fields = ("status", "motivo_moderacao")
        widgets = {
            "motivo_moderacao": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Informe o motivo da moderação (opcional)...",
                }
            ),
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
