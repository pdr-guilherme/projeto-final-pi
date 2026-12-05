from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import redirect, render

from core.forms import CadastroForm
from core.models import PerfilUsuario
from core.permissions import is_moderador_ou_403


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


def cadastro_view(request):
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)

    if request.method == "POST":
        form = CadastroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, "Conta criada com sucesso. Bem-vindo!")
            return redirect(settings.LOGIN_REDIRECT_URL)
    else:
        form = CadastroForm()

    return render(request, "core/cadastro.html", {"form": form})


def cadastro_auxiliar(request):
    return render(request, "core/cadastro_auxiliar.html")


@login_required()
@user_passes_test(is_moderador_ou_403)
def painel_moderacao(request):
    return render(request, "core/moderacao.html")
