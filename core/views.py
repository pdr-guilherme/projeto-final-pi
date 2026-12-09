from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import ArtistaForm, CadastroForm
from core.models import Artista, Avaliacao, Genero, Lancamento, PerfilUsuario
from core.permissions import is_moderador_ou_403


def home(request):
    generos_sel = [g for g in request.GET.getlist("genero") if g.isdigit()]
    formatos_sel = request.GET.getlist("formato")

    lancamentos = (
        Lancamento.objects.select_related("obra")
        .prefetch_related("obra__artistas")
        .order_by("-criado_em")
    )

    if generos_sel:
        lancamentos = lancamentos.filter(obra__generos__in=generos_sel).distinct()
    if formatos_sel:
        lancamentos = lancamentos.filter(formato__in=formatos_sel)

    contexto = {
        "lancamentos": lancamentos[:12],
        # opções do filtro, vindas do banco / do model
        "generos": Genero.objects.all(),
        "formatos": Lancamento.Formato.choices,
        # para manter os checkboxes marcados depois de filtrar
        "generos_sel": generos_sel,
        "formatos_sel": formatos_sel,
        "filtrando": bool(generos_sel or formatos_sel),
    }

    return render(request, "core/home.html", contexto)


def cadastro_lancamento(request):
    return render(request, "core/cadastro_lancamento.html")


def detalhe_lancamento(request, pk):
    lancamento = get_object_or_404(
        Lancamento.objects.select_related("obra", "gravadora"),
        pk=pk,
    )
    obra = lancamento.obra

    contexto = {
        "lancamento": lancamento,
        "obra": obra,
        "artistas": obra.artistas.all(),
        "generos": obra.generos.all(),
        "faixas": obra.faixas.all(),
        "avaliacoes": obra.avaliacoes.filter(
            status=Avaliacao.Status.PUBLICADA
        ).select_related("usuario"),
    }
    return render(request, "core/detalhe_lancamento.html", contexto)


@login_required()
def lista_artistas(request):
    artistas = Artista.objects.annotate(total_obras=Count("obras"))
    return render(request, "core/lista_artistas.html", {"artistas": artistas})


@login_required()
def detalhe_artista(request, pk):
    artista = get_object_or_404(Artista, pk=pk)
    obras = artista.obras.prefetch_related("lancamentos")
    return render(
        request,
        "core/detalhe_artista.html",
        {"artista": artista, "obras": obras},
    )


@login_required()
@permission_required("core.add_artista", raise_exception=True)
def cadastro_artista(request):
    form = ArtistaForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            artista = form.save()
            messages.success(request, f"Artista {artista.nome} cadastrado com sucesso!")
            return redirect("detalhe_artista", pk=artista.pk)
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_artista.html",
        {"form": form, "titulo": "Novo artista"},
    )


@login_required()
@permission_required("core.change_artista", raise_exception=True)
def editar_artista(request, pk):
    artista = get_object_or_404(Artista, pk=pk)
    form = ArtistaForm(request.POST or None, request.FILES or None, instance=artista)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, f"Artista {artista.nome} atualizado com sucesso!")
            return redirect("detalhe_artista", pk=artista.pk)
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_artista.html",
        {"form": form, "titulo": f"Editar artista: {artista.nome}", "artista": artista},
    )


@login_required()
@permission_required("core.delete_artista", raise_exception=True)
def excluir_artista(request, pk):
    artista = get_object_or_404(Artista, pk=pk)

    # obras em que este é o único artista: ficariam sem nenhum artista
    obras_orfas = [
        obra
        for obra in artista.obras.prefetch_related("artistas")
        if len(obra.artistas.all()) == 1
    ]

    if request.method == "POST":
        if obras_orfas:
            messages.error(
                request,
                "Não é possível excluir: há obras que ficariam sem artista.",
            )
            return redirect("detalhe_artista", pk=artista.pk)
        nome = artista.nome
        artista.delete()
        messages.success(request, f"Artista {nome} excluído com sucesso.")
        return redirect("lista_artistas")

    return render(
        request,
        "core/excluir_artista.html",
        {"artista": artista, "obras_orfas": obras_orfas},
    )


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
