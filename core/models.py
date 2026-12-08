from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField

from core.utils import caminho_avatar, caminho_capa, caminho_foto


class Artista(models.Model):
    nome = models.CharField(_("nome"), max_length=255)
    pais = CountryField(_("país"))
    ano_formacao = models.PositiveSmallIntegerField(
        _("ano de formação"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1800)],
    )
    bio = models.TextField(_("biografia"), blank=True)
    foto = models.ImageField(_("foto"), upload_to=caminho_foto, blank=True)

    class Meta:
        verbose_name = _("artista")
        verbose_name_plural = _("artistas")
        ordering = ("nome",)

    def __str__(self):
        return self.nome


class Gravadora(models.Model):
    nome = models.CharField(_("nome"), max_length=255)
    pais = CountryField(_("país"))
    ano_formacao = models.PositiveSmallIntegerField(
        _("ano de formação"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1800)],
    )

    class Meta:
        verbose_name = _("gravadora")
        verbose_name_plural = _("gravadoras")
        ordering = ("nome",)

    def __str__(self):
        return self.nome


class Genero(models.Model):
    nome = models.CharField(_("nome"), max_length=255, unique=True)

    class Meta:
        verbose_name = _("gênero")
        verbose_name_plural = _("gêneros")
        ordering = ("nome",)

    def __str__(self):
        return self.nome


class Obra(models.Model):
    class Categoria(models.TextChoices):
        ALBUM = "album", _("Álbum")
        EP = "ep", _("EP")
        SINGLE = "single", _("Single")
        COLETANEA = "coletanea", _("Coletânea")
        AO_VIVO = "ao_vivo", _("Ao vivo")

    titulo = models.CharField(_("título"), max_length=255)
    categoria = models.CharField(
        _("categoria"),
        max_length=20,
        choices=Categoria.choices,
    )
    ano_original = models.PositiveSmallIntegerField(
        _("ano original"),
        validators=[MinValueValidator(1800)],
    )
    capa = models.ImageField(_("capa"), upload_to=caminho_capa, blank=True)
    artistas = models.ManyToManyField(
        Artista,
        verbose_name=_("artistas"),
        related_name="obras",
    )
    generos = models.ManyToManyField(
        Genero,
        verbose_name=_("gêneros"),
        related_name="obras",
        blank=True,
    )
    criado_em = models.DateTimeField(_("criado em"), auto_now_add=True)
    editado_em = models.DateTimeField(_("editado em"), auto_now=True)

    class Meta:
        verbose_name = _("obra")
        verbose_name_plural = _("obras")
        ordering = ("titulo",)

    def __str__(self):
        return f"{self.titulo} ({self.ano_original})"


class Lancamento(models.Model):
    class Formato(models.TextChoices):
        VINIL = "vinil", _("Vinil")
        CD = "cd", _("CD")
        CASSETE = "cassete", _("Fita cassete")
        DIGITAL = "digital", _("Digital")
        DVD = "dvd", _("DVD / Blu-ray")
        OUTRO = "outro", _("Outro")

    obra = models.ForeignKey(
        Obra,
        verbose_name=_("obra"),
        on_delete=models.PROTECT,
        related_name="lancamentos",
    )
    formato = models.CharField(_("formato"), max_length=20, choices=Formato.choices)
    gravadora = models.ForeignKey(
        Gravadora,
        verbose_name=_("gravadora"),
        on_delete=models.PROTECT,
        related_name="lancamentos",
    )
    data_lancamento = models.DateField(_("data de lançamento"))
    capa = models.ImageField(
        _("capa"), upload_to=caminho_capa, blank=True
    )  # arte específica da edição
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("criado por"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lancamentos_criados",
    )
    criado_em = models.DateTimeField(_("criado em"), auto_now_add=True)
    editado_em = models.DateTimeField(_("editado em"), auto_now=True)

    class Meta:
        verbose_name = _("lançamento")
        verbose_name_plural = _("lançamentos")
        ordering = ("obra__titulo", "data_lancamento")
        constraints = [
            models.UniqueConstraint(
                fields=["obra", "formato", "gravadora", "data_lancamento"],
                name="unique_obra_formato_gravadora_data_lancamento",
            )
        ]

    def __str__(self):
        return (
            f"{self.obra.titulo} ({self.get_formato_display()}, "
            f"{self.data_lancamento.year})"
        )


class Faixa(models.Model):
    titulo = models.CharField(_("título"), max_length=255)
    numero = models.PositiveSmallIntegerField(_("número"))
    duracao = models.DurationField(
        _("duração"),
        null=True,
        blank=True,
        validators=[MinValueValidator(timedelta(seconds=1))],
    )
    obra = models.ForeignKey(
        Obra,
        verbose_name=_("obra"),
        on_delete=models.CASCADE,
        related_name="faixas",
    )

    class Meta:
        verbose_name = _("faixa")
        verbose_name_plural = _("faixas")
        ordering = ("obra_id", "numero", "titulo")
        constraints = [
            models.UniqueConstraint(
                fields=["obra", "numero"],
                name="unique_obra_numero",
            )
        ]

    def __str__(self):
        return self.titulo

    @property
    def duracao_formatada(self):
        if not self.duracao:
            return "-"
        total = int(self.duracao.total_seconds())
        return f"{total // 60}:{total % 60:02d}"


class ItemAcervo(models.Model):
    class Condicao(models.TextChoices):
        NOVO = "novo", _("Novo")
        USADO = "usado", _("Usado")
        DESGASTADO = "desgastado", _("Desgastado")

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("usuário"),
        on_delete=models.CASCADE,
        related_name="acervo",
    )
    lancamento = models.ForeignKey(
        Lancamento,
        verbose_name=_("lançamento"),
        on_delete=models.PROTECT,
        related_name="itens",
    )
    condicao = models.CharField(
        _("condição"),
        max_length=20,
        choices=Condicao.choices,
        blank=True,
    )
    adquirido_em = models.DateField(_("adquirido em"), null=True, blank=True)
    observacoes = models.TextField(_("observações"), blank=True)
    criado_em = models.DateTimeField(_("adicionado em"), auto_now_add=True)

    class Meta:
        verbose_name = _("item do acervo")
        verbose_name_plural = _("itens do acervo")
        ordering = ("-criado_em",)
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "lancamento"],
                name="item_unico_por_usuario",
            )
        ]

    def __str__(self):
        return f"{self.usuario.username} - {self.lancamento}"


class Avaliacao(models.Model):
    class Status(models.TextChoices):
        PUBLICADA = "publicada", _("Publicada")
        OCULTA = "oculta", _("Oculta")

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("usuário"),
        on_delete=models.CASCADE,
        related_name="avaliacoes",
    )
    obra = models.ForeignKey(
        Obra,
        verbose_name=_("obra"),
        on_delete=models.CASCADE,
        related_name="avaliacoes",
    )
    nota = models.PositiveSmallIntegerField(
        _("nota"), validators=[MinValueValidator(1), MaxValueValidator(10)]
    )  # dividir por 2 quando for exibir ao usuário
    texto = models.TextField(_("texto"), blank=True)
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PUBLICADA,
    )
    criado_em = models.DateTimeField(_("criado em"), auto_now_add=True)
    editado_em = models.DateTimeField(_("editado em"), auto_now=True)

    moderada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("moderada por"),
        on_delete=models.SET_NULL,
        related_name="avaliacoes_moderadas",
        null=True,
        blank=True,
    )
    motivo_moderacao = models.TextField(_("motivo da moderação"), blank=True)
    moderada_em = models.DateTimeField(_("moderado em"), null=True, blank=True)

    class Meta:
        verbose_name = _("avaliação")
        verbose_name_plural = _("avaliações")
        ordering = ("-criado_em",)
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "obra"],
                name="unique_usuario_obra",
            )
        ]
        permissions = [("moderar_avaliacao", _("Pode ocultar e restaurar avaliações"))]

    def __str__(self):
        return f"{self.usuario.username}: {self.obra} ({self.nota}/10)"

    @property
    def nota_estrelas(self):
        return self.nota / 2


class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("usuário"),
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    bio = models.TextField(_("biografia"), blank=True)
    pais = CountryField(_("país"), blank=True)
    avatar = models.ImageField(_("avatar"), upload_to=caminho_avatar, blank=True)

    class Meta:
        verbose_name = _("perfil de usuário")
        verbose_name_plural = _("perfis de usuários")
        ordering = ("id",)

    def __str__(self):
        return self.usuario.username
