"""Busca de conteúdo pelo algoritmo Knuth-Morris-Pratt (KMP)."""

from __future__ import annotations

from typing import Iterable, Callable

from .normalizacao import normalizar_texto
from .tabela_hash import TabelaHash


def construir_lps(padrao: str) -> list[int]:
    """Calcula a tabela LPS do padrão recebido, sem normalizá-lo.

    LPS[i] é o comprimento do maior prefixo próprio de padrao[:i+1]
    que também é sufixo desse trecho.
    """
    if not isinstance(padrao, str):
        raise TypeError("O padrão deve ser uma string.")

    lps = [0] * len(padrao)
    tamanho = 0  # comprimento do prefixo que também é sufixo
    i = 1

    while i < len(padrao):
        if padrao[i] == padrao[tamanho]:
            tamanho += 1
            lps[i] = tamanho
            i += 1
        elif tamanho > 0:
            # Reaproveita um prefixo menor, sem reiniciar a comparação.
            tamanho = lps[tamanho - 1]
        else:
            lps[i] = 0
            i += 1

    return lps


class KMP:
    """Prepara um padrão uma única vez e permite pesquisar vários textos."""

    __slots__ = ("_padrao", "_lps")

    def __init__(self, termo: str) -> None:
        normalizado = normalizar_texto(termo)
        # Uma pesquisa vazia ou apenas com espaços não aplica filtro.
        self._padrao = normalizado if normalizado.strip() else ""
        self._lps = tuple(construir_lps(self._padrao))

    @property
    def padrao(self) -> str:
        return self._padrao

    @property
    def lps(self) -> tuple[int, ...]:
        """Tabela imutável, útil para demonstração do algoritmo."""
        return self._lps

    def contem(self, texto: str) -> bool:
        """Verifica se o padrão aparece em qualquer posição do texto."""
        if not isinstance(texto, str):
            raise TypeError("O texto deve ser uma string.")
        if not self._padrao:
            return True
        return self._buscar(normalizar_texto(texto))

    def _buscar(self, texto: str, registrar: Callable | None = None) -> bool:
        """Núcleo compartilhado pela busca real e pela visualização."""
        if not self._padrao:
            return True
        i = j = 0
        while i < len(texto):
            antigo_i, antigo_j = i, j
            if texto[i] == self._padrao[j]:
                i += 1
                j += 1
                acao = "Correspondência"
                if j == len(self._padrao):
                    acao = "Padrão encontrado"
                    if registrar:
                        registrar(antigo_i, antigo_j, i, j, acao)
                    return True
            elif j > 0:
                j = self._lps[j - 1]
                acao = "Recuo pela LPS"
            else:
                i += 1
                acao = "Avanço no texto"
            if registrar:
                registrar(antigo_i, antigo_j, i, j, acao)
        return False

    def demonstrar(self, texto: str, limite: int = 2000):
        """Retorna o texto normalizado, resultado e os primeiros passos reais."""
        normalizado = normalizar_texto(texto)
        passos = []
        total = 0

        def registrar(*passo):
            nonlocal total
            total += 1
            if len(passos) < limite:
                passos.append(passo)

        encontrou = self._buscar(normalizado, registrar)
        return normalizado, encontrou, tuple(passos), total


def buscar_tarefas(
    termo: str,
    registros: Iterable[tuple[int, str, str]],
) -> list[int]:
    """Retorna IDs únicos cujo título OU descrição contenha o termo.

    Cada registro é (ID, título, descrição). O gerenciador poderá
    fornecer um gerador desses registros a partir da hash principal.
    O padrão é preparado uma vez para todos os registros, e os textos
    são pesquisados separadamente para evitar falsos positivos entre
    o fim do título e o começo da descrição.
    """
    pesquisador = KMP(termo)
    encontrados = TabelaHash[None]()

    for ident, titulo, descricao in registros:
        if pesquisador.contem(titulo) or pesquisador.contem(descricao):
            encontrados.inserir(ident, None)

    return sorted(ident for ident, _ in encontrados.itens())
