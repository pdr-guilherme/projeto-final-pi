from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Avg, Count, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from core.forms import CadastroForm, LancamentoForm
from core.models import Avaliacao, Genero, ItemAcervo, Lancamento, Obra, PerfilUsuario
from core.permissions import is_moderador_ou_403
from core.utils import formatar_duracao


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


@login_required()
@user_passes_test(is_moderador_ou_403)
def cadastro_lancamento(request):
    if request.method == "POST":
        form = LancamentoForm(request.POST, request.FILES)
        if form.is_valid():
            lancamento = form.save(commit=False)
            lancamento.criado_por = request.user
            lancamento.save()
            messages.success(request, "Lançamento cadastrado com sucesso.")
            return redirect("home")
    else:
        form = LancamentoForm()

    return render(request, "core/cadastro_lancamento.html", {"form": form})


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
@user_passes_test(is_moderador_ou_403)
def edicao_lancamento(request, pk):
    lancamento = get_object_or_404(Lancamento.objects.select_related("obra"), pk=pk)

    if request.method == "POST":
        form = LancamentoForm(request.POST, request.FILES, instance=lancamento)
        if form.is_valid():
            form.save()
            messages.success(request, "Lançamento atualizado com sucesso.")
            return redirect("detalhe_lancamento", pk=lancamento.pk)
        else:
            for erro in form.non_field_errors():
                messages.error(request, erro)
    else:
        form = LancamentoForm(instance=lancamento)

    return render(
        request,
        "core/cadastro_lancamento.html",
        {"form": form, "lancamento": lancamento},
    )


@login_required()
@user_passes_test(is_moderador_ou_403)
def exclusao_lancamento(request, pk):
    lancamento = get_object_or_404(Lancamento.objects.select_related("obra"), pk=pk)

    if request.method == "POST":
        try:
            lancamento.delete()
        except ProtectedError as erro:
            total = len(erro.protected_objects)
            messages.error(
                request,
                f"Não é possível excluir: este lançamento está no acervo de "
                f"{total} usuário(s).",
            )
        else:
            messages.success(request, "Lançamento excluído.")
        return redirect("detalhe_obra", pk=lancamento.obra_id)

    return render(request, "core/exclusao_lancamento.html", {"lancamento": lancamento})


@login_required
def detalhe_obra(request, pk):
    obra = get_object_or_404(
        Obra.objects.prefetch_related("artistas", "generos"), pk=pk
    )

    faixas = list(obra.faixas.all())
    duracao_total = sum((f.duracao for f in faixas if f.duracao), timedelta())

    lancamentos = obra.lancamentos.select_related("gravadora").order_by(
        "data_lancamento"
    )
    ids_acervo = set(
        ItemAcervo.objects.filter(
            usuario=request.user, lancamento__obra=obra
        ).values_list("lancamento_id", flat=True)
    )

    publicadas = obra.avaliacoes.filter(status=Avaliacao.Status.PUBLICADA)
    resumo = publicadas.aggregate(media=Avg("nota"), total=Count("id"))
    media_estrelas = resumo["media"] / 2 if resumo["media"] is not None else None

    minha_avaliacao = Avaliacao.objects.filter(usuario=request.user, obra=obra).first()
    minha_oculta = bool(
        minha_avaliacao and minha_avaliacao.status == Avaliacao.Status.OCULTA
    )
    contexto = {
        "obra": obra,
        "faixas": faixas,
        "duracao_total": formatar_duracao(duracao_total) if duracao_total else "",
        "lancamentos": lancamentos,
        "ids_acervo": ids_acervo,
        "avaliacoes": publicadas.select_related("usuario"),
        "resumo": resumo,
        "media_estrelas": media_estrelas,
        "minha_avaliacao": minha_avaliacao,
        "minha_oculta": minha_oculta,
    }

    return render(request, "core/detalhe_obra.html", contexto)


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
