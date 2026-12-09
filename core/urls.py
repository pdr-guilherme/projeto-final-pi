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
    path(
        "avaliacoes/<int:pk>/moderar/",
        views.moderar_avaliacao,
        name="moderar_avaliacao",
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
    # Rotas de detalhes
    path("disco/<int:pk>/", views.detalhe_lancamento, name="detalhe_lancamento"),
    # rotas de avaliacao
    path("disco/<int:pk>/avaliar/", views.avaliar_obra, name="avaliar_obra"),
    path(
        "disco/<int:pk>/avaliacao/excluir/",
        views.excluir_avaliacao,
        name="excluir_avaliacao",
    ),
    # Rotas de artista
    path("artistas/", views.lista_artistas, name="lista_artistas"),
    path("artistas/novo/", views.cadastro_artista, name="cadastro_artista"),
    path("artistas/<int:pk>/", views.detalhe_artista, name="detalhe_artista"),
    path("artistas/<int:pk>/editar/", views.editar_artista, name="editar_artista"),
    path("artistas/<int:pk>/excluir/", views.excluir_artista, name="excluir_artista"),
    # Rotas de gravadoraa
    path("gravadoras/", views.lista_gravadoras, name="lista_gravadoras"),
    path("gravadoras/novo/", views.cadastro_gravadora, name="cadastro_gravadora"),
    path(
        "gravadoras/<int:pk>/editar/", views.editar_gravadora, name="editar_gravadora"
    ),
    path(
        "gravadoras/<int:pk>/excluir/",
        views.excluir_gravadora,
        name="excluir_gravadora",
    ),  # noqa: E501
    # Rotas de genero
    path("generos/", views.lista_generos, name="lista_generos"),
    path("generos/novo/", views.cadastro_genero, name="cadastro_genero"),
    path("generos/<int:pk>/editar/", views.editar_genero, name="editar_genero"),
    path("generos/<int:pk>/excluir/", views.excluir_genero, name="excluir_genero"),
    # Rotas de usuário
    path("contas/", include("django.contrib.auth.urls")),
    path("cadastro/", views.cadastro_view, name="cadastro"),
    path("perfil/", views.perfil, name="perfil"),
]
