import uuid
from pathlib import Path


def extrair_extensao(filename):
    return Path(filename).suffix.lower()


def montar_nome(extensao):
    return f"{uuid.uuid4().hex}{extensao}"


def caminho_foto(instance, filename):
    extensao = extrair_extensao(filename)
    return f"fotos/{montar_nome(extensao)}"


def caminho_capa(instance, filename):
    extensao = extrair_extensao(filename)
    return f"capas/{montar_nome(extensao)}"


def caminho_avatar(instance, filename):
    extensao = extrair_extensao(filename)
    return f"avatares/{montar_nome(extensao)}"


def formatar_duracao(duracao):
    total = int(duracao.total_seconds())
    horas, resto = divmod(total, 3600)
    minutos, segundos = divmod(resto, 60)
    if horas:
        return f"{horas}:{minutos:02d}:{segundos:02d}"
    return f"{minutos}:{segundos:02d}"
