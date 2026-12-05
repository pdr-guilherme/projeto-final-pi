import pytest
from django.contrib.auth.models import Group, User

from core.tests.factories import UsuarioFactory


@pytest.fixture(autouse=True)
def senha_rapida(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def usuario(db) -> User:
    return UsuarioFactory()


@pytest.fixture
def moderador(db) -> User:
    usuario = UsuarioFactory()
    grupo = Group.objects.get(name="Moderadores")
    usuario.groups.add(grupo)
    return usuario
