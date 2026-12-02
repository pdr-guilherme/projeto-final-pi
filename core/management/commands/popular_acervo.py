from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import (
    Artista,
    Avaliacao,
    Faixa,
    Genero,
    Gravadora,
    ItemAcervo,
    Lancamento,
    Obra,
    PerfilUsuario,
)

User = get_user_model()

SENHA_PADRAO = "senha123"  # só pra desenvolvimento, nunca usar em produção

PERMISSOES_MODERADOR = [
    f"{acao}_{modelo}"
    for modelo in ("obra", "faixa", "artista", "gravadora", "genero")
    for acao in ("view", "add", "change")
] + [
    "view_lancamento",
    "change_lancamento",
    "view_avaliacao",
    "change_avaliacao",
    "moderar_avaliacao",
]

USUARIOS = [
    {
        "username": "moderador",
        "pais": "BR",
        "bio": "Conta de teste com permissões de moderação.",
        "moderador": True,
    },
    {"username": "ana", "pais": "BR", "bio": "Conta de teste.", "moderador": False},
    {"username": "bruno", "pais": "PT", "bio": "", "moderador": False},
]

GRAVADORAS = [
    {"nome": "Factory Records", "pais": "GB", "ano_formacao": 1978},
    {"nome": "Rough Trade", "pais": "GB", "ano_formacao": 1978},
    {"nome": "Sub Pop", "pais": "US", "ano_formacao": 1986},
    {"nome": "Polydor", "pais": "DE", "ano_formacao": 1913},
]

ARTISTAS = [
    {
        "nome": "Joy Division",
        "pais": "GB",
        "ano_formacao": 1976,
        "bio": "Banda de pós-punk de Manchester.",
    },
    {
        "nome": "The Smiths",
        "pais": "GB",
        "ano_formacao": 1982,
        "bio": "Banda de indie rock de Manchester.",
    },
    {
        "nome": "Nirvana",
        "pais": "US",
        "ano_formacao": 1987,
        "bio": "Banda de grunge de Aberdeen, Washington.",
    },
    {
        "nome": "Os Mutantes",
        "pais": "BR",
        "ano_formacao": 1966,
        "bio": "Banda da Tropicália, de São Paulo.",
    },
    # campos opcionais vazios, e sem nenhuma obra ligada
    {"nome": "Artista sem dados", "pais": "BR", "ano_formacao": None, "bio": ""},
]

GENEROS = ["Pós-punk", "Indie rock", "Grunge", "Tropicália", "Rock alternativo"]

C = Obra.Categoria
F = Lancamento.Formato

# faixas: (título, (minutos, segundos)) ou None quando a duração é desconhecida
# lançamentos: "criado_por" é opcional (padrão: moderador)
# durações e datas aproximadas, só pra teste
OBRAS = [
    {
        "titulo": "Unknown Pleasures",
        "categoria": C.ALBUM,
        "ano_original": 1979,
        "artistas": ["Joy Division"],
        "generos": ["Pós-punk"],
        "faixas": [
            ("Disorder", (3, 32)),
            ("Day of the Lords", (4, 50)),
            ("Candidate", (3, 5)),
            ("Insight", (4, 29)),
        ],
        "lancamentos": [
            {
                "formato": F.VINIL,
                "gravadora": "Factory Records",
                "data": date(1979, 6, 15),
            },
            # edição de teste, pra mostrar uma obra com dois lançamentos
            {
                "formato": F.CD,
                "gravadora": "Factory Records",
                "data": date(1990, 1, 1),
                "criado_por": "ana",
            },
        ],
    },
    {
        "titulo": "The Smiths",
        "categoria": C.ALBUM,
        "ano_original": 1984,
        "artistas": ["The Smiths"],
        "generos": ["Indie rock", "Rock alternativo"],
        "faixas": [
            ("Reel Around the Fountain", (5, 59)),
            ("You've Got Everything Now", (3, 59)),
            ("Miserable Lie", (4, 27)),
        ],
        "lancamentos": [
            {
                "formato": F.VINIL,
                "gravadora": "Rough Trade",
                "data": date(1984, 2, 20),
            },
        ],
    },
    {
        "titulo": "Bleach",
        "categoria": C.ALBUM,
        "ano_original": 1989,
        "artistas": ["Nirvana"],
        "generos": ["Grunge", "Rock alternativo"],
        "faixas": [
            ("Blew", (2, 54)),
            ("Floyd the Barber", (2, 18)),
            ("About a Girl", (2, 48)),
            ("School", (2, 42)),
        ],
        "lancamentos": [
            {"formato": F.CD, "gravadora": "Sub Pop", "data": date(1989, 6, 15)},
        ],
    },
    {
        "titulo": "Os Mutantes",
        "categoria": C.ALBUM,
        "ano_original": 1968,
        "artistas": ["Os Mutantes"],
        "generos": ["Tropicália"],
        "faixas": [
            ("Panis et Circenses", (2, 15)),
            ("A Minha Menina", (3, 20)),
            ("Faixa sem duração conhecida", None),
        ],
        "lancamentos": [
            {"formato": F.DIGITAL, "gravadora": "Polydor", "data": date(1968, 6, 1)},
        ],
    },
    # sem faixas, pra testar o contador em 0
    {
        "titulo": "Louder Than Bombs",
        "categoria": C.COLETANEA,
        "ano_original": 1987,
        "artistas": ["The Smiths"],
        "generos": ["Indie rock"],
        "faixas": [],
        "lancamentos": [
            {
                "formato": F.CASSETE,
                "gravadora": "Rough Trade",
                "data": date(1987, 3, 30),
            },
        ],
    },
    # fictícia: dois artistas e nenhum gênero, pra testar a M2M e o blank=True
    {
        "titulo": "Coletânea de teste",
        "categoria": C.COLETANEA,
        "ano_original": 2000,
        "artistas": ["Joy Division", "Nirvana"],
        "generos": [],
        "faixas": [("Faixa de teste", (3, 0))],
        "lancamentos": [
            {"formato": F.OUTRO, "gravadora": "Rough Trade", "data": date(2000, 1, 1)},
        ],
    },
    # fictícia: obra sem nenhum lançamento (pode ser excluída pelo moderador)
    {
        "titulo": "Obra sem lançamentos (teste)",
        "categoria": C.SINGLE,
        "ano_original": 2001,
        "artistas": ["Os Mutantes"],
        "generos": [],
        "faixas": [],
        "lancamentos": [],
    },
]

# o lançamento é identificado por (título da obra, formato)
ACERVO = [
    {
        "usuario": "ana",
        "obra": "Unknown Pleasures",
        "formato": F.VINIL,
        "condicao": ItemAcervo.Condicao.USADO,
        "adquirido_em": date(2020, 5, 10),
        "observacoes": "Item de teste.",
    },
    {
        "usuario": "ana",
        "obra": "Bleach",
        "formato": F.CD,
        "condicao": ItemAcervo.Condicao.NOVO,
        "adquirido_em": None,
        "observacoes": "",
    },
    # mesma obra, outra edição, outro usuário
    {
        "usuario": "bruno",
        "obra": "Unknown Pleasures",
        "formato": F.CD,
        "condicao": ItemAcervo.Condicao.DESGASTADO,
        "adquirido_em": date(2018, 3, 2),
        "observacoes": "",
    },
    {
        "usuario": "bruno",
        "obra": "The Smiths",
        "formato": F.VINIL,
        "condicao": "",  # campo opcional vazio
        "adquirido_em": None,
        "observacoes": "",
    },
    {
        "usuario": "moderador",
        "obra": "Os Mutantes",
        "formato": F.DIGITAL,
        "condicao": "",
        "adquirido_em": None,
        "observacoes": "",
    },
]

# nota de 1 a 10 (exibida como estrelas, dividindo por 2)
AVALIACOES = [
    {
        "usuario": "ana",
        "obra": "Unknown Pleasures",
        "nota": 10,
        "texto": "Texto de teste.",
    },
    {
        "usuario": "bruno",
        "obra": "Unknown Pleasures",
        "nota": 9,
        "texto": "Texto de teste.",
    },
    {"usuario": "ana", "obra": "Bleach", "nota": 7, "texto": "Texto de teste."},
    {"usuario": "bruno", "obra": "The Smiths", "nota": 8, "texto": ""},  # só a nota
    # avaliação do próprio moderador (ele não pode moderar a si mesmo)
    {"usuario": "moderador", "obra": "Bleach", "nota": 6, "texto": "Texto de teste."},
    # já oculta, pra testar a listagem e a restauração
    {
        "usuario": "bruno",
        "obra": "Bleach",
        "nota": 2,
        "texto": "Texto de teste que foi ocultado.",
        "status": Avaliacao.Status.OCULTA,
        "motivo": "Ocultada de propósito, só pra teste.",
    },
]


class Command(BaseCommand):
    help = (
        "Popula o banco com dados de exemplo (catálogo, usuários, acervo e avaliações)."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        usuarios = self.criar_usuarios()
        self.criar_catalogo(usuarios)
        self.criar_acervo(usuarios)
        self.criar_avaliacoes(usuarios)

        self.stdout.write(
            self.style.SUCCESS(
                f"Pronto: {User.objects.count()} usuários, "
                f"{Artista.objects.count()} artistas, "
                f"{Gravadora.objects.count()} gravadoras, "
                f"{Genero.objects.count()} gêneros, "
                f"{Obra.objects.count()} obras, "
                f"{Lancamento.objects.count()} lançamentos, "
                f"{Faixa.objects.count()} faixas, "
                f"{ItemAcervo.objects.count()} itens de acervo, "
                f"{Avaliacao.objects.count()} avaliações."
            )
        )
        self.stdout.write(
            f"Usuários de teste (senha: {SENHA_PADRAO}): moderador, ana, bruno"
        )

    def criar_grupo_moderadores(self):
        grupo, _criado = Group.objects.get_or_create(name="Moderadores")
        permissoes = Permission.objects.filter(
            content_type__app_label="core", codename__in=PERMISSOES_MODERADOR
        )
        grupo.permissions.add(*permissoes)

        faltando = set(PERMISSOES_MODERADOR) - {p.codename for p in permissoes}
        if faltando:
            self.stdout.write(
                self.style.WARNING(
                    f"Permissões não encontradas (falta migrate?): {sorted(faltando)}"
                )
            )
        return grupo

    def criar_usuarios(self):
        grupo = self.criar_grupo_moderadores()
        usuarios = {}
        for dados in USUARIOS:
            usuario, criado = User.objects.get_or_create(
                username=dados["username"],
                defaults={"email": f"{dados['username']}@exemplo.com"},
            )
            if criado:
                usuario.set_password(SENHA_PADRAO)
                usuario.is_staff = dados["moderador"]  # entra no admin
                usuario.save()
                # o perfil já foi criado pelo signal, aqui só preenchemos
                PerfilUsuario.objects.update_or_create(
                    usuario=usuario,
                    defaults={"pais": dados["pais"], "bio": dados["bio"]},
                )
            if dados["moderador"]:
                usuario.groups.add(grupo)
            usuarios[dados["username"]] = usuario
        return usuarios

    def criar_catalogo(self, usuarios):
        for dados in GRAVADORAS:
            Gravadora.objects.get_or_create(
                nome=dados["nome"],
                defaults={"pais": dados["pais"], "ano_formacao": dados["ano_formacao"]},
            )

        for dados in ARTISTAS:
            Artista.objects.get_or_create(
                nome=dados["nome"],
                defaults={k: v for k, v in dados.items() if k != "nome"},
            )

        for nome in GENEROS:
            Genero.objects.get_or_create(nome=nome)

        for dados in OBRAS:
            obra, _criada = Obra.objects.get_or_create(
                titulo=dados["titulo"],
                ano_original=dados["ano_original"],
                defaults={"categoria": dados["categoria"]},
            )
            obra.artistas.add(*Artista.objects.filter(nome__in=dados["artistas"]))
            obra.generos.add(*Genero.objects.filter(nome__in=dados["generos"]))

            for numero, (titulo, duracao) in enumerate(dados["faixas"], start=1):
                Faixa.objects.get_or_create(
                    obra=obra,
                    numero=numero,
                    defaults={
                        "titulo": titulo,
                        "duracao": timedelta(minutes=duracao[0], seconds=duracao[1])
                        if duracao
                        else None,
                    },
                )

            for lanc in dados["lancamentos"]:
                Lancamento.objects.get_or_create(
                    obra=obra,
                    formato=lanc["formato"],
                    gravadora=Gravadora.objects.get(nome=lanc["gravadora"]),
                    data_lancamento=lanc["data"],
                    defaults={
                        "criado_por": usuarios[lanc.get("criado_por", "moderador")]
                    },
                )

    def criar_acervo(self, usuarios):
        for dados in ACERVO:
            lancamento = Lancamento.objects.get(
                obra__titulo=dados["obra"], formato=dados["formato"]
            )
            ItemAcervo.objects.get_or_create(
                usuario=usuarios[dados["usuario"]],
                lancamento=lancamento,
                defaults={
                    "condicao": dados["condicao"],
                    "adquirido_em": dados["adquirido_em"],
                    "observacoes": dados["observacoes"],
                },
            )

    def criar_avaliacoes(self, usuarios):
        for dados in AVALIACOES:
            status = dados.get("status", Avaliacao.Status.PUBLICADA)
            defaults = {
                "nota": dados["nota"],
                "texto": dados["texto"],
                "status": status,
            }
            if status == Avaliacao.Status.OCULTA:
                defaults.update(
                    moderada_por=usuarios["moderador"],
                    moderada_em=timezone.now(),
                    motivo_moderacao=dados["motivo"],
                )
            Avaliacao.objects.get_or_create(
                usuario=usuarios[dados["usuario"]],
                obra=Obra.objects.get(titulo=dados["obra"]),
                defaults=defaults,
            )
