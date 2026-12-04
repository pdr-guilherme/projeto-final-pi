from django.urls import include, path

from core import views

urlpatterns = [
    # Rota principal (Home)
    path("", views.home, name="home"),
    # Rotas de cadastro
    path("cadastro/lancamento/", views.cadastro_lancamento, name="cadastro_lancamento"),
    path("cadastro/auxiliar/", views.cadastro_auxiliar, name="cadastro_auxiliar"),
    # Rotas de detalhes
<<<<<<< Updated upstream
    path("disco/detalhes/", views.detalhe_lancamento, name="detalhe_lancamento"),
    path("artista/detalhes/", views.detalhe_artista, name="detalhe_artista"),
=======
    path('disco/<int:pk>/', views.detalhe_lancamento, name='detalhe_lancamento'),
    path('artista/detalhes/', views.detalhe_artista, name='detalhe_artista'),
    
>>>>>>> Stashed changes
    # Rotas de usuário
    path("contas/", include("django.contrib.auth.urls")),
    path("cadastro/", views.cadastro_view, name="cadastro"),
    path("perfil/", views.perfil, name="perfil"),
]
