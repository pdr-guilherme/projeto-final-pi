import pytest
from django.contrib.auth.models import User

from core.tests.factories import UsuarioFactory


@pytest.fixture(autouse=True)
def senha_rapida(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def usuario(db) -> User:
    return UsuarioFactory()
