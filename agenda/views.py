from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from .models import Turma, Evento
from .forms import EventoForm, TurmaForm

TIPOS_AVALIACAO = ["prova", "trabalho", "reposicao"]


def _listagem_do_evento(evento):
    """Nome da rota da lista em que o evento aparece (compromissos ou avaliações)."""
    if evento.tipo in TIPOS_AVALIACAO:
        return "agenda:avaliacoes"
    return "agenda:meus_compromissos"


@never_cache
@login_required
def index(request):
    return render(request, "agenda/dashboard.html")


@never_cache
@login_required
def criar_evento(request):
    tipo_inicial = request.GET.get("tipo", "compromisso")
    if request.method == "POST":
        form = EventoForm(request.POST)

        if form.is_valid():
            evento = form.save()
            messages.success(request, "Cadastrado com sucesso!")
            if evento.tipo in ["prova", "trabalho", "reposicao"]:
                return redirect("agenda:avaliacoes")
            return redirect("agenda:meus_compromissos")
    else:
        form = EventoForm(initial={"tipo": tipo_inicial})

    return render(
        request,
        "agenda/evento_form.html",
        {"form": form}
    )


@never_cache
@login_required
def editar_evento(request, pk):
    evento = get_object_or_404(Evento, pk=pk)
    # Guardada antes de montar o formulário: ele altera a instância em memória
    # mesmo quando a validação falha, e o "Cancelar" deve voltar para a lista
    # onde o evento realmente está salvo.
    listagem_atual = _listagem_do_evento(evento)

    if request.method == "POST":
        form = EventoForm(request.POST, instance=evento)

        if form.is_valid():
            if form.has_changed():
                evento = form.save()
                messages.success(request, "Alterações salvas com sucesso!")
            else:
                messages.info(request, "Nenhuma alteração foi feita.")
            # O tipo pode ter mudado: vai para a lista em que o evento está agora.
            return redirect(_listagem_do_evento(evento))
    else:
        form = EventoForm(instance=evento)

    return render(
        request,
        "agenda/evento_form.html",
        {"form": form, "evento": evento, "voltar_para": listagem_atual}
    )


@never_cache
@login_required
def excluir_evento(request, pk):
    evento = get_object_or_404(Evento, pk=pk)
    eh_avaliacao = evento.tipo in ["prova", "trabalho", "reposicao"]
    if request.method == "POST":
        evento.delete()
        messages.success(request, "Registro removido com sucesso.")
    return redirect("agenda:avaliacoes" if eh_avaliacao else "agenda:meus_compromissos")


@never_cache
@login_required
def meus_compromissos(request):
    eventos = Evento.objects.filter(tipo="compromisso").order_by("data", "horario_inicio")
    return render(
        request,
        "agenda/meus_compromissos.html",
        {"eventos": eventos}
    )


@never_cache
@login_required
def avaliacoes(request):
    eventos = Evento.objects.filter(
        tipo__in=["prova", "trabalho", "reposicao"]
    ).order_by("data", "horario_inicio")
    return render(
        request,
        "agenda/avaliacoes.html",
        {"eventos": eventos}
    )


@never_cache
@login_required
def minhas_turmas(request):
    turmas = Turma.objects.all()
    return render(request, "agenda/minhas_turmas.html", {"turmas": turmas})


@never_cache
@login_required
def nova_turma(request):
    if request.method == "POST":
        form = TurmaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Turma cadastrada com sucesso!")
            return redirect("agenda:minhas_turmas")
    else:
        form = TurmaForm()
    return render(request, "agenda/turma_form.html", {"form": form})


@never_cache
@login_required
def excluir_turma(request, pk):
    turma = get_object_or_404(Turma, pk=pk)
    if request.method == "POST":
        turma.delete()
        messages.success(request, "Turma removida com sucesso.")
    return redirect("agenda:minhas_turmas")