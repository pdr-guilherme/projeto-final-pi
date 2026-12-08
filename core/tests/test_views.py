from http import HTTPStatus

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse
from pytest_django.asserts import assertRedirects, assertTemplateUsed

from core.tests.factories import PerfilUsuarioFactory


class TestLoginView:
    @pytest.fixture(autouse=True)
    def preparar(self):
        self.url = reverse("login")

    def test_get_mostra_template(self, client: Client):
        resposta = client.get(self.url)
        assertTemplateUsed(resposta, "registration/login.html")

    def test_post_autentica_usuario(self, usuario, client: Client):
        resposta = client.post(
            self.url,
            {"username": usuario.username, "password": "senha123"},
        )

        assertRedirects(
            resposta,
            reverse(settings.LOGIN_REDIRECT_URL),
            fetch_redirect_response=False,
        )
        assert resposta.wsgi_request.user.is_authenticated

    def test_post_invalido_reexibe_com_erro(self, usuario, client: Client):
        resposta = client.post(
            self.url,
            {"username": usuario.username, "password": "senha_errada"},
        )

        assert resposta.status_code == HTTPStatus.OK
        assertTemplateUsed(resposta, "registration/login.html")
        assert resposta.context["form"].errors


class TestCadastroView:
    @pytest.fixture(autouse=True)
    def preparar(self):
        self.url = reverse("cadastro")
        self.dados = {
            "username": "usuario",
            "email": "usuario@teste.com",
            "password1": "$3nh@123",
            "password2": "$3nh@123",
        }

    def test_get_mostra_template(self, client: Client):
        resposta = client.get(self.url)

        assert resposta.status_code == HTTPStatus.OK
        assertTemplateUsed(resposta, "core/cadastro.html")
        assert "form" in resposta.context

    def test_post_cadastra_usuario(self, db, client: Client):
        resposta = client.post(self.url, self.dados)

        assert resposta.status_code == HTTPStatus.FOUND, resposta.context["form"].errors
        assertRedirects(
            resposta,
            reverse(settings.LOGIN_REDIRECT_URL),
            fetch_redirect_response=False,
        )
        assert resposta.wsgi_request.user.is_authenticated

        usuario = User.objects.filter(email=self.dados["email"]).first()
        assert usuario is not None

    def test_get_autenticado_redireciona_para_home(self, usuario, client: Client):
        client.force_login(usuario)

        resposta = client.get(self.url)

        assertRedirects(
            resposta,
            reverse(settings.LOGIN_REDIRECT_URL),
            fetch_redirect_response=False,
        )


class TestPerfilView:
    @pytest.fixture(autouse=True)
    def preparar(self, usuario):
        self.url = reverse("perfil")
        self.perfil = PerfilUsuarioFactory(usuario=usuario)

    def test_get_mostra_perfil(self, usuario, client: Client):
        client.force_login(usuario)

        resposta = client.get(self.url)

        assert resposta.status_code == HTTPStatus.OK
        assertTemplateUsed(resposta, "core/perfil.html")
        assert "perfil" in resposta.context
        assert resposta.context["perfil"] == self.perfil

    def test_get_nao_autenticado_redireciona(self, client: Client):
        resposta = client.get(self.url)

        assertRedirects(
            resposta,
            f"/contas/{settings.LOGIN_URL}/?next={self.url}",
            fetch_redirect_response=False,  # não precisa seguir até a página de login
        )


class TestAreaModeracao:
    @pytest.fixture(autouse=True)
    def preparar(self):
        self.url = reverse("moderacao")

    def test_get_moderador(self, moderador, client: Client):
        client.force_login(moderador)

        resposta = client.get(self.url)

        assert resposta.status_code == HTTPStatus.OK

    def test_get_nao_autenticado(self, client: Client):
        resposta = client.get(self.url)

        assertRedirects(
            resposta,
            f"/contas/{settings.LOGIN_URL}/?next={self.url}",
            fetch_redirect_response=False,
        )

    def test_get_usuario_comum(self, usuario, client: Client):
        client.force_login(usuario)

        resposta = client.get(self.url)

        assert resposta.status_code == HTTPStatus.FORBIDDEN
