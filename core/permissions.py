from django.core.exceptions import PermissionDenied


def is_moderador(usuario):
    """Verifica se um usuário qualquer faz parte do grupo Moderadores."""
    return usuario.groups.filter(name="Moderadores").exists()


def is_moderador_ou_403(usuario):
    """Verifica se um usuário é moderador, caso contrário, retorna um erro."""
    if is_moderador(usuario):
        return True
    raise PermissionDenied
