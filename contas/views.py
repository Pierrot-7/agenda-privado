from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.shortcuts import render, redirect

from .forms import LoginForm, CadastroForm

User = get_user_model()


@never_cache
def login_usuario(request):
    if request.user.is_authenticated:
        return redirect("agenda:index")

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        senha = form.cleaned_data["senha"]

        usuario = authenticate(
            request,
            username=email,
            password=senha,
        )

        if usuario is not None:
            login(request, usuario)
            return redirect("agenda:index")

        messages.error(
            request,
            "E-mail ou senha inválidos."
        )

    return render(
        request,
        "contas/login.html",
        {"form": form},
    )


@never_cache
def cadastro_usuario(request):
    if request.user.is_authenticated:
        return redirect("agenda:index")

    form = CadastroForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        senha = form.cleaned_data["senha"]

        User.objects.create_user(
            username=email,
            email=email,
            password=senha,
        )

        messages.success(
            request,
            "Cadastro realizado! Agora você pode entrar."
        )

        return redirect("login")

    return render(
        request,
        "contas/cadastro.html",
        {"form": form},
    )


@never_cache
@login_required
def inicio(request):
    return render(request, "contas/inicio.html")

@never_cache
def sair_usuario(request):
    logout(request)
    request.session.flush()
    messages.info(request, "Sessão encerrada com sucesso.")
    return redirect("login")


@never_cache
@login_required
def excluir_conta(request):
    if request.method == "POST":
        usuario = request.user
        logout(request)
        request.session.flush()
        usuario.delete()
        messages.success(request, "Sua conta foi excluída permanentemente.")
        return redirect("login")

    return render(request, "contas/confirmar_exclusao.html")