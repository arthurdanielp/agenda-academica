"""Min-Heap binária indexada por ID, sem heapq ou dict."""

from __future__ import annotations

from datetime import date
from typing import Callable

from .tabela_hash import TabelaHash


class HeapIndexada:
    """Armazena IDs e consulta as prioridades na fonte principal de dados.

    A função obter_chave(id) deve retornar (prioridade, prazo), com
    prazo do tipo date. O ID é acrescentado como desempate final.
    A menor chave representa a tarefa mais prioritária.

    A fonte de dados deve conter cada ID da heap e suas chaves devem
    permanecer estáveis durante uma operação. Após alterar a chave de
    uma tarefa, chame atualizar(id) antes de qualquer outra operação.
    """

    def __init__(self, obter_chave: Callable[[int], tuple[int, date]]) -> None:
        self._vetor: list[int] = []
        self._posicoes = TabelaHash[int]()
        self._obter_chave = obter_chave

    def __len__(self) -> int:
        return len(self._vetor)

    def contem(self, id_tarefa: int) -> bool:
        return self._posicoes.contem(id_tarefa)

    def ids(self) -> tuple[int, ...]:
        """Retorna uma cópia imutável do vetor, não uma lista ordenada."""
        return tuple(self._vetor)

    def _chave(self, id_tarefa: int) -> tuple[int, date, int]:
        prioridade, prazo = self._obter_chave(id_tarefa)
        return prioridade, prazo, id_tarefa

    def _menor(self, i: int, j: int) -> bool:
        return self._chave(self._vetor[i]) < self._chave(self._vetor[j])

    def _trocar(self, i: int, j: int) -> None:
        """Toda troca atualiza também o índice auxiliar."""
        self._vetor[i], self._vetor[j] = self._vetor[j], self._vetor[i]
        self._posicoes.inserir(self._vetor[i], i)
        self._posicoes.inserir(self._vetor[j], j)

    def _sift_up(self, i: int) -> None:
        while i > 0:
            pai = (i - 1) // 2
            if not self._menor(i, pai):
                break
            self._trocar(i, pai)
            i = pai

    def _sift_down(self, i: int) -> None:
        tamanho = len(self._vetor)
        while 2 * i + 1 < tamanho:
            esquerdo = 2 * i + 1
            direito = esquerdo + 1
            menor = esquerdo
            if direito < tamanho and self._menor(direito, esquerdo):
                menor = direito
            if not self._menor(menor, i):
                break
            self._trocar(i, menor)
            i = menor

    def _reorganizar(self, i: int) -> None:
        """Corrige uma única posição sem precisar da chave antiga."""
        if i > 0 and self._menor(i, (i - 1) // 2):
            self._sift_up(i)
        else:
            self._sift_down(i)

    def inserir(self, id_tarefa: int) -> None:
        """Insere um ID que já existe na fonte principal."""
        if self._posicoes.contem(id_tarefa):
            raise ValueError(f"ID {id_tarefa} já está na heap.")

        # Verifica a existência da tarefa antes de alterar a estrutura.
        self._chave(id_tarefa)
        i = len(self._vetor)
        self._vetor.append(id_tarefa)
        self._posicoes.inserir(id_tarefa, i)
        self._sift_up(i)

    def consultar_minimo(self) -> int:
        """Retorna o ID mais prioritário; lança IndexError se vazia."""
        if not self._vetor:
            raise IndexError("A heap está vazia.")
        return self._vetor[0]

    def atualizar(self, id_tarefa: int) -> None:
        """Reorganiza o ID depois de alterar sua prioridade ou prazo."""
        i = self._posicoes.buscar(id_tarefa)
        self._reorganizar(i)

    def remover(self, id_tarefa: int) -> int:
        """Remove qualquer ID; lança KeyError se ele não estiver na heap."""
        i = self._posicoes.buscar(id_tarefa)
        ultimo = self._vetor.pop()
        self._posicoes.remover(id_tarefa)

        # Se a tarefa removida era a última, não há posição a preencher.
        if i == len(self._vetor):
            return id_tarefa

        # Preenche a posição vazia com o último elemento.
        self._vetor[i] = ultimo
        self._posicoes.inserir(ultimo, i)

        # Pode ser necessário subir ou descer.
        self._reorganizar(i)
        return id_tarefa

    def extrair_minimo(self) -> int:
        """Remove e retorna o ID mais prioritário."""
        return self.remover(self.consultar_minimo())
