from http import HTTPStatus

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse
from pytest_django.asserts import assertRedirects, assertTemplateUsed

from core.tests.factories import PerfilUsuarioFactory


class TestPerfilView:
    @pytest.fixture(autouse=True)
    def preparar(self, usuario):
        self.url = reverse("perfil")
        self.perfil = PerfilUsuarioFactory(usuario=usuario)

    def test_perfil_get(self, usuario, client: Client):
        client.force_login(usuario)
        resposta = client.get(self.url)

        assert resposta.status_code == HTTPStatus.OK
        assertTemplateUsed(resposta, "core/perfil.html")
        assert "perfil" in resposta.context
        assert resposta.context["perfil"] == self.perfil

    def test_perfil_get_nao_autenticado(self, client: Client):
        resposta = client.get(self.url)

        assertRedirects(
            resposta,
            f"{settings.LOGIN_URL}?next={self.url}",
            fetch_redirect_response=False,  # não precisa seguir até a página de login
        )
