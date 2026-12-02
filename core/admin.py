from django.contrib import admin
from django.db.models import Count
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core import models


@admin.register(models.Artista)
class ArtistaAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "pais", "ano_formacao")
    search_fields = ("nome", "pais", "bio")
    list_filter = ("pais",)


@admin.register(models.Gravadora)
class GravadoraAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "pais", "ano_formacao")
    search_fields = ("nome", "pais")
    list_filter = ("pais",)


@admin.register(models.Genero)
class GeneroAdmin(admin.ModelAdmin):
    list_display = ("id", "nome")
    search_fields = ("nome",)


class FaixaInline(admin.TabularInline):
    model = models.Faixa
    extra = 0
    fields = ("numero", "titulo", "duracao")
    ordering = ("numero",)


@admin.register(models.Obra)
class ObraAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "titulo",
        "categoria",
        "ano_original",
        "lista_artistas",
        "total_faixas",
    )
    search_fields = ("titulo", "artistas__nome")  # necessário pro autocomplete
    list_filter = ("categoria", "generos")
    autocomplete_fields = ("artistas", "generos")
    inlines = (FaixaInline,)  # editar as faixas dentro da página da obra

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .prefetch_related(
                "artistas"
            )  # busca os artistas de todas as obras de uma vez
            .annotate(_total_faixas=Count("faixas", distinct=True))
        )

    @admin.display(description=_("artistas"))
    def lista_artistas(self, obj):
        return ", ".join(artista.nome for artista in obj.artistas.all())

    @admin.display(description=_("faixas"), ordering="_total_faixas")
    def total_faixas(self, obj):
        return obj._total_faixas


@admin.register(models.Lancamento)
class LancamentoAdmin(admin.ModelAdmin):
    list_display = ("id", "obra", "formato", "gravadora", "data_lancamento")
    search_fields = ("obra__titulo", "gravadora__nome")  # necessário pro autocomplete
    list_filter = ("formato", "gravadora", "data_lancamento")
    date_hierarchy = "data_lancamento"
    list_select_related = ("obra", "gravadora")
    autocomplete_fields = ("obra", "gravadora")
    readonly_fields = ("criado_por",)

    def save_model(self, request, obj, form, change):
        if not change:  # só na criação: registra quem cadastrou
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(models.Faixa)
class FaixaAdmin(admin.ModelAdmin):
    list_display = ("id", "titulo", "numero", "obra", "duracao_formatada")
    search_fields = ("titulo", "obra__titulo")
    list_filter = ("obra__categoria",)
    list_select_related = ("obra",)
    autocomplete_fields = ("obra",)

    @admin.display(description=_("duração"), ordering="duracao")
    def duracao_formatada(self, obj):
        if obj.duracao is None:
            return "-"
        minutos, segundos = divmod(int(obj.duracao.total_seconds()), 60)
        return f"{minutos}:{segundos:02d}"


@admin.register(models.ItemAcervo)
class ItemAcervoAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "lancamento", "condicao", "adquirido_em")
    search_fields = ("usuario__username", "lancamento__obra__titulo")
    list_filter = ("condicao", "lancamento__formato")
    list_select_related = ("usuario", "lancamento__obra")
    autocomplete_fields = ("usuario", "lancamento")


@admin.register(models.Avaliacao)
class AvaliacaoAdmin(admin.ModelAdmin):
    list_display = ("id", "obra", "usuario", "nota", "status", "criado_em")
    search_fields = ("obra__titulo", "usuario__username", "texto")
    list_filter = ("status", "nota")
    list_select_related = ("obra", "usuario")
    autocomplete_fields = ("obra", "usuario")
    actions = ("ocultar", "restaurar")

    def get_readonly_fields(self, request, obj=None):
        campos = ("moderada_por", "moderada_em", "criado_em", "editado_em")
        if not request.user.is_superuser:
            # o moderador mexe só em status e motivo, nunca no conteúdo
            campos += ("usuario", "obra", "nota", "texto")
        return campos

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            obj.moderada_por = request.user
            obj.moderada_em = timezone.now()
        super().save_model(request, obj, form, change)

    def has_moderar_permission(self, request):
        return request.user.has_perm("core.moderar_avaliacao")

    def _moderar(self, request, queryset, status):
        # o moderador não modera as próprias avaliações
        atualizadas = queryset.exclude(usuario=request.user).update(
            status=status,
            moderada_por=request.user,
            moderada_em=timezone.now(),
        )
        self.message_user(
            request, _("%(n)d avaliação(ões) atualizada(s).") % {"n": atualizadas}
        )

    @admin.action(
        description=_("Ocultar avaliações selecionadas"),
        permissions=["moderar"],
    )
    def ocultar(self, request, queryset):
        self._moderar(request, queryset, models.Avaliacao.Status.OCULTA)

    @admin.action(
        description=_("Restaurar avaliações selecionadas"),
        permissions=["moderar"],
    )
    def restaurar(self, request, queryset):
        self._moderar(request, queryset, models.Avaliacao.Status.PUBLICADA)


@admin.register(models.PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "pais")
    search_fields = ("usuario__username", "usuario__email", "pais")
    list_filter = ("pais",)
    list_select_related = ("usuario",)
    autocomplete_fields = ("usuario",)
