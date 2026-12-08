from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from core.models import PerfilUsuario

User = get_user_model()


@receiver(post_save, sender=User)
def criar_perfil_usuario(sender, instance, created, **kwargs):
    if created:
        PerfilUsuario.objects.create(usuario=instance)


@receiver(post_migrate, dispatch_uid="core_criar_grupo_moderadores")
def criar_grupo_moderadores(sender, **kwargs):
    if sender.name != "core":
        return

    moderadores, _ = Group.objects.get_or_create(name="Moderadores")

    codenames = [
        f"{acao}_{modelo}"
        for modelo in (
            "obra",
            "faixa",
            "artista",
            "gravadora",
            "genero",
            "lancamento",
            "avaliacao",
        )
        for acao in ("view", "add", "change")
    ] + [
        "moderar_avaliacao",
    ]

    permissoes = Permission.objects.filter(
        content_type__app_label="core",
        codename__in=codenames,
    )
    moderadores.permissions.set(permissoes)
