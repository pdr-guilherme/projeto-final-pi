from django.urls import include, path

from core import views

urlpatterns = [
    # Rota principal (Home)
    path("", views.home, name="home"),
    # Rotas de cadastro
    path("cadastro/lancamento/", views.cadastro_lancamento, name="cadastro_lancamento"),
    path("cadastro/auxiliar/", views.cadastro_auxiliar, name="cadastro_auxiliar"),
    # Rotas de detalhes
    path("disco/<int:pk>/", views.detalhe_lancamento, name="detalhe_lancamento"),
    # Rotas de artista
    path("artistas/", views.lista_artistas, name="lista_artistas"),
    path("artistas/novo/", views.cadastro_artista, name="cadastro_artista"),
    path("artistas/<int:pk>/", views.detalhe_artista, name="detalhe_artista"),
    path("artistas/<int:pk>/editar/", views.editar_artista, name="editar_artista"),
    path("artistas/<int:pk>/excluir/", views.excluir_artista, name="excluir_artista"),
    # Rotas de usuário
    path("contas/", include("django.contrib.auth.urls")),
    path("cadastro/", views.cadastro_view, name="cadastro"),
    path("perfil/", views.perfil, name="perfil"),
    path("moderacao", views.painel_moderacao, name="moderacao"),
]
