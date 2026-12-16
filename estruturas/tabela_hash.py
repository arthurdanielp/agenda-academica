"""Tabela hash para IDs inteiros, com encadeamento separado."""

from __future__ import annotations

from typing import Generic, Iterator, TypeVar

V = TypeVar("V")


class _No(Generic[V]):
    """Registro de um bucket, ligado ao próximo registro da cadeia."""

    __slots__ = ("chave", "valor", "proximo")

    def __init__(
        self, chave: int, valor: V, proximo: _No[V] | None = None
    ) -> None:
        self.chave = chave
        self.valor = valor
        self.proximo = proximo


class TabelaHash(Generic[V]):
    """Associa IDs inteiros a valores, sem usar dict.

    Cada instância possui seu próprio vetor de buckets.
    Inserir uma chave existente atualiza o valor sem aumentar o tamanho.
    """

    FATOR_MAXIMO = 0.75

    def __init__(self, capacidade_inicial: int = 16) -> None:
        if type(capacidade_inicial) is not int or capacidade_inicial < 1:
            raise ValueError("A capacidade deve ser um inteiro positivo.")

        # Cada posição aponta para o primeiro nó de uma lista encadeada.
        self._buckets: list[_No[V] | None] = [None] * capacidade_inicial
        self._tamanho = 0

    @property
    def capacidade(self) -> int:
        return len(self._buckets)

    @property
    def fator_carga(self) -> float:
        return self._tamanho / self.capacidade

    def __len__(self) -> int:
        return self._tamanho

    def _indice(self, chave: int) -> int:
        if type(chave) is not int:
            raise TypeError("A chave deve ser um ID inteiro.")
        return chave % self.capacidade

    def inserir(self, chave: int, valor: V) -> None:
        """Insere uma nova chave ou atualiza uma chave existente."""
        indice = self._indice(chave)
        atual = self._buckets[indice]

        # Procura a chave na cadeia para evitar registros duplicados.
        while atual is not None:
            if atual.chave == chave:
                atual.valor = valor
                return
            atual = atual.proximo

        # Cresce apenas se uma nova inserção ultrapassar o limite.
        if self._tamanho + 1 > self.FATOR_MAXIMO * self.capacidade:
            self._redimensionar(self.capacidade * 2)
            indice = self._indice(chave)

        # Inserção no início da cadeia.
        self._buckets[indice] = _No(chave, valor, self._buckets[indice])
        self._tamanho += 1

    def buscar(self, chave: int) -> V:
        """Retorna o valor ou lança KeyError se a chave não existir."""
        atual = self._buckets[self._indice(chave)]
        while atual is not None:
            if atual.chave == chave:
                return atual.valor
            atual = atual.proximo
        raise KeyError(chave)

    def contem(self, chave: int) -> bool:
        """Verifica a existência da chave, mesmo se o valor for None."""
        atual = self._buckets[self._indice(chave)]
        while atual is not None:
            if atual.chave == chave:
                return True
            atual = atual.proximo
        return False

    def remover(self, chave: int) -> V:
        """Remove e retorna o valor ou lança KeyError se ausente."""
        indice = self._indice(chave)
        anterior = None
        atual = self._buckets[indice]

        while atual is not None:
            if atual.chave == chave:
                if anterior is None:
                    self._buckets[indice] = atual.proximo
                else:
                    anterior.proximo = atual.proximo

                self._tamanho -= 1
                return atual.valor

            anterior = atual
            atual = atual.proximo

        raise KeyError(chave)

    def itens(self) -> Iterator[tuple[int, V]]:
        """Percorre os pares (ID, valor), sem garantir ordenação.

        Não modifique a tabela durante a iteração.
        """
        for primeiro in self._buckets:
            atual = primeiro
            while atual is not None:
                yield atual.chave, atual.valor
                atual = atual.proximo

    def _redimensionar(self, nova_capacidade: int) -> None:
        """Redistribui os nós existentes segundo a nova capacidade."""
        novos_buckets: list[_No[V] | None] = [None] * nova_capacidade

        for primeiro in self._buckets:
            atual = primeiro
            while atual is not None:
                proximo = atual.proximo
                indice = atual.chave % nova_capacidade

                # Reaproveita o nó, sem buscar chaves duplicadas.
                atual.proximo = novos_buckets[indice]
                novos_buckets[indice] = atual
                atual = proximo

        self._buckets = novos_buckets
        # O número de elementos não muda durante o rehashing.
