from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django.db.models import Count, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import (
    ArtistaForm,
    AvaliacaoForm,
    CadastroForm,
    GeneroForm,
    GravadoraForm,
)
from core.models import Artista, Avaliacao, Genero, Gravadora, Lancamento, PerfilUsuario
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

    avaliacoes = obra.avaliacoes.filter(
        status=Avaliacao.Status.PUBLICADA
    ).select_related("usuario")

    minha_avaliacao = None
    if request.user.is_authenticated:
        minha_avaliacao = obra.avaliacoes.filter(usuario=request.user).first()
        avaliacoes = avaliacoes.exclude(usuario=request.user)

    contexto = {
        "lancamento": lancamento,
        "obra": obra,
        "artistas": obra.artistas.all(),
        "generos": obra.generos.all(),
        "faixas": obra.faixas.all(),
        "avaliacoes": avaliacoes,
        "minha_avaliacao": minha_avaliacao,
    }
    return render(request, "core/detalhe_lancamento.html", contexto)


@login_required()
def avaliar_obra(request, pk):
    lancamento = get_object_or_404(Lancamento.objects.select_related("obra"), pk=pk)
    obra = lancamento.obra
    avaliacao = Avaliacao.objects.filter(usuario=request.user, obra=obra).first()

    form = AvaliacaoForm(request.POST or None, instance=avaliacao)
    if request.method == "POST":
        if form.is_valid():
            nova = form.save(commit=False)
            nova.usuario = request.user
            nova.obra = obra
            nova.save()
            messages.success(
                request,
                "Avaliação atualizada!" if avaliacao else "Avaliação publicada!",
            )
            return redirect("detalhe_lancamento", pk=lancamento.pk)
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )

    contexto = {
        "form": form,
        "lancamento": lancamento,
        "obra": obra,
        "avaliacao": avaliacao,
    }
    return render(request, "core/avaliar_obra.html", contexto)


@login_required()
def excluir_avaliacao(request, pk):
    lancamento = get_object_or_404(Lancamento.objects.select_related("obra"), pk=pk)
    avaliacao = get_object_or_404(Avaliacao, usuario=request.user, obra=lancamento.obra)

    if request.method == "POST":
        avaliacao.delete()
        messages.success(request, "Avaliação excluída com sucesso.")
        return redirect("detalhe_lancamento", pk=lancamento.pk)

    return render(
        request,
        "core/excluir_avaliacao.html",
        {"lancamento": lancamento, "avaliacao": avaliacao},
    )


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
    perfil_usuario, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    contexto = {
        "usuario": request.user,
        "perfil": perfil_usuario,
    }
    return render(request, "core/perfil.html", contexto)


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


@login_required()
def lista_gravadoras(request):
    gravadoras = Gravadora.objects.annotate(total_lancamentos=Count("lancamentos"))
    return render(request, "core/lista_gravadoras.html", {"gravadoras": gravadoras})


@login_required()
@permission_required("core.add_gravadora", raise_exception=True)
def cadastro_gravadora(request):
    form = GravadoraForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            gravadora = form.save()
            messages.success(
                request, f"Gravadora {gravadora.nome} cadastrada com sucesso!"
            )
            return redirect("lista_gravadoras")
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_gravadora.html",
        {"form": form, "titulo": "Nova gravadora"},
    )


@login_required()
@permission_required("core.change_gravadora", raise_exception=True)
def editar_gravadora(request, pk):
    gravadora = get_object_or_404(Gravadora, pk=pk)
    form = GravadoraForm(request.POST or None, instance=gravadora)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(
                request, f"Gravadora {gravadora.nome} atualizada com sucesso!"
            )
            return redirect("lista_gravadoras")
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_gravadora.html",
        {"form": form, "titulo": f"Editar gravadora: {gravadora.nome}"},
    )


@login_required()
@permission_required("core.delete_gravadora", raise_exception=True)
def excluir_gravadora(request, pk):
    gravadora = get_object_or_404(Gravadora, pk=pk)

    if request.method == "POST":
        nome = gravadora.nome
        try:
            gravadora.delete()
        except ProtectedError:  # noqa: F821
            messages.error(
                request,
                f"Não é possível excluir {nome}: existem lançamentos cadastrados com essa gravadora.",  # noqa: E501
            )
            return redirect("lista_gravadoras")
        messages.success(request, f"Gravadora {nome} excluída com sucesso.")
        return redirect("lista_gravadoras")

    return render(
        request,
        "core/excluir_gravadora.html",
        {"gravadora": gravadora, "total_lancamentos": gravadora.lancamentos.count()},
    )


@login_required()
def lista_generos(request):
    generos = Genero.objects.annotate(total_obras=Count("obras"))
    return render(request, "core/lista_generos.html", {"generos": generos})


@login_required()
@permission_required("core.add_genero", raise_exception=True)
def cadastro_genero(request):
    form = GeneroForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            genero = form.save()
            messages.success(request, f"Gênero {genero.nome} cadastrado com sucesso!")
            return redirect("lista_generos")
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_genero.html",
        {"form": form, "titulo": "Novo gênero"},
    )


@login_required()
@permission_required("core.change_genero", raise_exception=True)
def editar_genero(request, pk):
    genero = get_object_or_404(Genero, pk=pk)
    form = GeneroForm(request.POST or None, instance=genero)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, f"Gênero {genero.nome} atualizado com sucesso!")
            return redirect("lista_generos")
        messages.error(
            request, "Não foi possível salvar. Corrija os campos destacados."
        )
    return render(
        request,
        "core/form_genero.html",
        {"form": form, "titulo": f"Editar gênero: {genero.nome}"},
    )


@login_required()
@permission_required("core.delete_genero", raise_exception=True)
def excluir_genero(request, pk):
    genero = get_object_or_404(Genero, pk=pk)

    if request.method == "POST":
        nome = genero.nome
        genero.delete()
        messages.success(request, f"Gênero {nome} excluído com sucesso.")
        return redirect("lista_generos")

    return render(
        request,
        "core/excluir_genero.html",
        {"genero": genero, "total_obras": genero.obras.count()},
    )


def cadastro_auxiliar(request):
    return render(request, "core/cadastro_auxiliar.html")


@login_required()
@user_passes_test(is_moderador_ou_403)
def painel_moderacao(request):
    return render(request, "core/moderacao.html")
