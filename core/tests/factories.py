import factory
from factory.django import DjangoModelFactory

from core.models import PerfilUsuario


class UsuarioFactory(DjangoModelFactory):
    class Meta:
        model = "auth.User"  # o mesmo que settings.AUTH_USER_MODEL
        django_get_or_create = ("username",)

    username = factory.Sequence(lambda n: f"usuario{n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@exemplo.com")
    password = factory.django.Password("senha123")


class PerfilUsuarioFactory(DjangoModelFactory):
    class Meta:
        model = PerfilUsuario

    usuario = factory.SubFactory(UsuarioFactory)
    bio = factory.Faker("paragraph")
    pais = factory.Faker("random_element", elements=["BR", "GB", "US", "DE", "JP"])

    class Params:
        com_avatar = factory.Trait(
            avatar=factory.django.ImageField(filename="avatar.jpg"),
        )

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        # o signal já criou o perfil junto com o usuário: só preenchemos
        usuario = kwargs.pop("usuario")
        perfil, _ = model_class.objects.get_or_create(usuario=usuario)
        for campo, valor in kwargs.items():
            setattr(perfil, campo, valor)
        perfil.save()
        return perfil
