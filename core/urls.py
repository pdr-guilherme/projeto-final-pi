from django.urls import include, path

from core import views

urlpatterns = [
    # Rota principal (Home)
    path("", views.home, name="home"),
    # Lançamentos
    path("lancamentos/novo/", views.cadastro_lancamento, name="cadastro_lancamento"),
    path("lancamentos/<int:pk>/", views.detalhe_lancamento, name="detalhe_lancamento"),
    path(
        "lancamentos/<int:pk>/editar/",
        views.edicao_lancamento,
        name="edicao_lancamento",
    ),
    path(
        "lancamentos/<int:pk>/apagar/",
        views.exclusao_lancamento,
        name="exclusao_lancamento",
    ),
    # Obras
    path("obras/<int:pk>/", views.detalhe_obra, name="detalhe_obra"),
    path("obras/", views.lista_obras, name="lista_obras"),
    path("obras/nova/", views.cadastro_obra, name="cadastro_obra"),
    path("obras/<int:pk>/editar/", views.edicao_obra, name="edicao_obra"),
    path("obras/<int:pk>/apagar/", views.exclusao_obra, name="exclusao_obra"),
    path("obras/<int:pk>/avaliar/", views.avaliar_obra, name="avaliar_obra"),
    path(
        "obras/<int:pk>/avaliar/apagar/",
        views.exclusao_avaliacao,
        name="exclusao_avaliacao",
    ),
    # Acervo
    path("acervo/", views.meu_acervo, name="meu_acervo"),
    path(
        "acervo/adicionar/<int:lancamento_pk>/",
        views.adicionar_acervo,
        name="adicionar_acervo",
    ),
    path("acervo/<int:pk>/editar/", views.edicao_acervo, name="edicao_acervo"),
    path("acervo/<int:pk>/remover/", views.exclusao_acervo, name="exclusao_acervo"),
    path("cadastro/auxiliar/", views.cadastro_auxiliar, name="cadastro_auxiliar"),
    # Rotas de detalhes
    path("artista/detalhes/", views.detalhe_artista, name="detalhe_artista"),
    # Rotas de usuário
    path("contas/", include("django.contrib.auth.urls")),
    path("cadastro/", views.cadastro_view, name="cadastro"),
    path("perfil/", views.perfil, name="perfil"),
    path("moderacao", views.painel_moderacao, name="moderacao"),
]
