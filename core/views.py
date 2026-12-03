from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from core.models import PerfilUsuario


def home(request):
    return render(request, "core/home.html")


def cadastro_lancamento(request):
    return render(request, "core/cadastro_lancamento.html")


def detalhe_lancamento(request):
    return render(request, "core/detalhe_lancamento.html")


def detalhe_artista(request):
    return render(request, "core/detalhe_artista.html")


@login_required()
def perfil(request):
    perfil = PerfilUsuario.objects.get(usuario=request.user)
    return render(request, "core/perfil.html", {"perfil": perfil})


def cadastro_auxiliar(request):
    return render(request, "core/cadastro_auxiliar.html")


def login_view(request):
    return render(request, "core/login.html")
