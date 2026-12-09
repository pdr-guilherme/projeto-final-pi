from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.forms import (
    AvaliacaoForm,
    CadastroForm,
    FaixaFormSet,
    ItemAcervoForm,
    LancamentoForm,
    ModeracaoAvaliacaoForm,
    ObraForm,
)
from core.models import (
    Artista,
    Avaliacao,
    Genero,
    ItemAcervo,
    Lancamento,
    Obra,
    PerfilUsuario,
)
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
            return redirect("detalhe_obra", pk=lancamento.obra_id)
        else:
            for erro in form.non_field_errors():
                messages.error(request, erro)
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


@login_required()
@user_passes_test(is_moderador_ou_403)
def cadastro_obra(request):
    if request.method == "POST":
        form = ObraForm(request.POST, request.FILES)  # FILES: por causa da capa
        formset = FaixaFormSet(request.POST, request.FILES)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                obra = form.save()
                formset.instance = obra
                formset.save()
            messages.success(request, "Obra cadastrada com sucesso.")
            return redirect("detalhe_obra", pk=obra.pk)
    else:
        form = ObraForm()
        formset = FaixaFormSet()

    return render(
        request,
        "core/cadastro_obra.html",
        {"form": form, "formset": formset},
    )


@login_required
def lista_obras(request):
    q = request.GET.get("q", "").strip()
    genero = request.GET.get("genero", "")
    categoria = request.GET.get("categoria", "")
    artista = request.GET.get("artista", "")

    filtradas = Obra.objects.all()
    if q:
        filtradas = filtradas.filter(
            Q(titulo__icontains=q) | Q(artistas__nome__icontains=q)
        )
    if genero.isdigit():
        filtradas = filtradas.filter(generos=genero)
    if artista.isdigit():
        filtradas = filtradas.filter(artistas=artista)
    if categoria in Obra.Categoria.values:
        filtradas = filtradas.filter(categoria=categoria)

    publicadas = Q(avaliacoes__status=Avaliacao.Status.PUBLICADA)
    obras = (
        Obra.objects.filter(pk__in=filtradas.values("pk"))
        .prefetch_related("artistas")  # artistas de todas as obras numa query só
        .annotate(
            media=Avg("avaliacoes__nota", filter=publicadas),
            total_avaliacoes=Count("avaliacoes", filter=publicadas),
        )
    )

    pagina = Paginator(obras, 12).get_page(request.GET.get("page"))
    for obra in pagina:  # a nota vai de 1 a 10, mostramos de 0,5 a 5 estrelas
        obra.media_estrelas = obra.media / 2 if obra.media is not None else None

    # querystring sem "page": mantém os filtros ao trocar de página
    params = request.GET.copy()
    params.pop("page", None)

    contexto = {
        "pagina": pagina,
        "q": q,
        "genero_sel": genero,
        "categoria_sel": categoria,
        "artista_sel": artista,
        "generos": Genero.objects.all(),
        "artistas": Artista.objects.filter(obras__isnull=False).distinct(),
        "categorias": Obra.Categoria.choices,
        "querystring": params.urlencode(),
        "filtrando": bool(q or genero or categoria or artista),
    }
    return render(request, "core/lista_obras.html", contexto)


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

    pode_moderar = request.user.has_perm("core.moderar_avaliacao")
    avaliacoes_qs = (
        obra.avaliacoes.all() if pode_moderar else publicadas
    ).select_related("usuario")

    contexto = {
        "obra": obra,
        "faixas": faixas,
        "duracao_total": formatar_duracao(duracao_total) if duracao_total else "",
        "lancamentos": lancamentos,
        "ids_acervo": ids_acervo,
        "avaliacoes": avaliacoes_qs,
        "resumo": resumo,
        "media_estrelas": media_estrelas,
        "minha_avaliacao": minha_avaliacao,
        "minha_oculta": minha_oculta,
    }

    return render(request, "core/detalhe_obra.html", contexto)


@login_required()
@user_passes_test(is_moderador_ou_403)
def edicao_obra(request, pk):
    obra = get_object_or_404(Obra, pk=pk)

    if request.method == "POST":
        form = ObraForm(request.POST, request.FILES, instance=obra)
        formset = FaixaFormSet(request.POST, request.FILES, instance=obra)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            messages.success(request, "Obra atualizada com sucesso.")
            return redirect("detalhe_obra", pk=obra.pk)
    else:
        form = ObraForm(instance=obra)
        formset = FaixaFormSet(instance=obra)

    return render(
        request,
        "core/cadastro_obra.html",
        {"form": form, "formset": formset, "obra": obra},
    )


@login_required()
@user_passes_test(is_moderador_ou_403)
def exclusao_obra(request, pk):
    obra = get_object_or_404(Obra, pk=pk)

    if request.method == "POST":
        try:
            obra.delete()
        except ProtectedError as erro:
            # PROTECT em Lancamento.obra: o Django barra antes de apagar qualquer coisa
            total = len(erro.protected_objects)
            messages.error(
                request,
                f"Não é possível excluir: esta obra tem {total} lançamento(s) "
                "cadastrado(s). Exclua os lançamentos primeiro.",
            )
            return redirect("detalhe_obra", pk=obra.pk)
        messages.success(request, "Obra excluída.")
        return redirect("lista_obras")

    return render(request, "core/exclusao_obra.html", {"obra": obra})


@login_required
def meu_acervo(request):
    formato_sel = request.GET.get("formato", "")
    condicao_sel = request.GET.get("condicao", "")

    itens = (
        ItemAcervo.objects.filter(usuario=request.user)
        .select_related("lancamento__obra", "lancamento__gravadora")
        .prefetch_related("lancamento__obra__artistas")
    )

    if formato_sel in Lancamento.Formato.values:
        itens = itens.filter(lancamento__formato=formato_sel)
    if condicao_sel in ItemAcervo.Condicao.values:
        itens = itens.filter(condicao=condicao_sel)

    contexto = {
        "itens": itens,
        "formatos": Lancamento.Formato.choices,
        "condicoes": ItemAcervo.Condicao.choices,
        "formato_sel": formato_sel,
        "condicao_sel": condicao_sel,
        "filtrando": bool(formato_sel or condicao_sel),
    }
    return render(request, "core/meu_acervo.html", contexto)


@login_required
def adicionar_acervo(request, lancamento_pk):
    lancamento = get_object_or_404(
        Lancamento.objects.select_related("obra", "gravadora"),
        pk=lancamento_pk,
    )

    if request.method == "POST":
        form = ItemAcervoForm(request.POST, usuario=request.user)
        if form.is_valid():
            item = form.save(commit=False)
            item.usuario = request.user
            item.save()
            messages.success(request, "Item adicionado ao seu acervo.")
            return redirect("detalhe_obra", pk=lancamento.obra_id)
        else:
            for erro in form.non_field_errors():
                messages.error(request, erro)
    else:
        form = ItemAcervoForm(
            usuario=request.user,
            initial={"lancamento": lancamento},
        )

    return render(
        request,
        "core/form_acervo.html",
        {"form": form, "lancamento": lancamento},
    )


@login_required
def edicao_acervo(request, pk):
    item = get_object_or_404(
        ItemAcervo.objects.select_related("lancamento__obra"),
        pk=pk,
        usuario=request.user,
    )

    if request.method == "POST":
        form = ItemAcervoForm(request.POST, instance=item, usuario=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Item do acervo atualizado com sucesso.")
            return redirect("meu_acervo")
        else:
            for erro in form.non_field_errors():
                messages.error(request, erro)
    else:
        form = ItemAcervoForm(instance=item, usuario=request.user)

    return render(
        request,
        "core/form_acervo.html",
        {"form": form, "item": item},
    )


@login_required
def exclusao_acervo(request, pk):
    item = get_object_or_404(
        ItemAcervo.objects.select_related("lancamento__obra"),
        pk=pk,
        usuario=request.user,
    )

    if request.method == "POST":
        item.delete()
        messages.success(request, "Item removido do seu acervo.")
        return redirect("meu_acervo")

    return render(request, "core/exclusao_acervo.html", {"item": item})


@login_required
def avaliar_obra(request, pk):
    obra = get_object_or_404(Obra, pk=pk)
    avaliacao = Avaliacao.objects.filter(usuario=request.user, obra=obra).first()

    if request.method == "POST":
        form = AvaliacaoForm(request.POST, instance=avaliacao)
        if form.is_valid():
            nova_avaliacao = form.save(commit=False)
            nova_avaliacao.usuario = request.user
            nova_avaliacao.obra = obra
            nova_avaliacao.save()
            if avaliacao:
                messages.success(request, "Sua avaliação foi atualizada.")
            else:
                messages.success(request, "Avaliação publicada com sucesso.")
            return redirect("detalhe_obra", pk=obra.pk)
    else:
        form = AvaliacaoForm(instance=avaliacao)

    return render(
        request,
        "core/avaliar_obra.html",
        {"form": form, "obra": obra, "avaliacao": avaliacao},
    )


@login_required
def exclusao_avaliacao(request, pk):
    avaliacao = get_object_or_404(
        Avaliacao.objects.select_related("obra"),
        obra_id=pk,
        usuario=request.user,
    )

    if request.method == "POST":
        avaliacao.delete()
        messages.success(request, "Sua avaliação foi excluída.")
        return redirect("detalhe_obra", pk=pk)

    return render(
        request,
        "core/exclusao_avaliacao.html",
        {"avaliacao": avaliacao, "obra": avaliacao.obra},
    )


@login_required
@permission_required("core.moderar_avaliacao", raise_exception=True)
def moderar_avaliacao(request, pk):
    avaliacao = get_object_or_404(
        Avaliacao.objects.select_related("obra", "usuario"),
        pk=pk,
    )

    if request.method == "POST":
        form = ModeracaoAvaliacaoForm(request.POST, instance=avaliacao)
        if form.is_valid():
            avaliacao_atualizada = form.save(commit=False)
            avaliacao_atualizada.moderada_por = request.user
            avaliacao_atualizada.moderada_em = timezone.now()
            if avaliacao_atualizada.status == Avaliacao.Status.PUBLICADA:
                avaliacao_atualizada.motivo_moderacao = ""
            avaliacao_atualizada.save()
            messages.success(request, "Status da avaliação atualizado.")
            return redirect("detalhe_obra", pk=avaliacao.obra_id)
    else:
        form = ModeracaoAvaliacaoForm(instance=avaliacao)

    return render(
        request,
        "core/moderar_avaliacao.html",
        {"form": form, "avaliacao": avaliacao, "obra": avaliacao.obra},
    )
