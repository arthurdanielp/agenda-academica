"""Normalização textual reutilizável pela Trie e pela pesquisa de conteúdo."""

import unicodedata


def normalizar_texto(texto: str) -> str:
    """Ignora diferenças de acentuação e caixa, preservando espaços."""
    if not isinstance(texto, str):
        raise TypeError("O texto deve ser uma string.")

    # A decomposição separa letras de marcas como til, acento e cedilha.
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    return "".join(
        caractere
        for caractere in decomposto
        if not unicodedata.category(caractere).startswith("M")
    )
