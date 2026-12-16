"""Árvore AVL que indexa tarefas pela chave composta (prazo, ID)."""

from __future__ import annotations

from datetime import date
from typing import Iterator

Chave = tuple[date, int]


class _No:
    __slots__ = ("chave", "esquerda", "direita", "altura")

    def __init__(self, chave: Chave) -> None:
        self.chave = chave
        self.esquerda: _No | None = None
        self.direita: _No | None = None
        self.altura = 1


class ArvoreAVL:
    """Índice cronológico de tarefas; não armazena seus objetos completos.

    A unicidade global dos IDs é responsabilidade do gerenciador central.
    A árvore rejeita a repetição de uma mesma chave (prazo, ID).
    """

    def __init__(self) -> None:
        self._raiz: _No | None = None
        self._tamanho = 0

    def __len__(self) -> int:
        return self._tamanho

    @staticmethod
    def _validar_data(prazo: date) -> None:
        if type(prazo) is not date:
            raise TypeError("O prazo deve ser do tipo datetime.date.")

    @classmethod
    def _validar_chave(cls, prazo: date, id_tarefa: int) -> Chave:
        cls._validar_data(prazo)
        if type(id_tarefa) is not int:
            raise TypeError("O ID deve ser um inteiro.")
        return prazo, id_tarefa

    @staticmethod
    def _altura(no: _No | None) -> int:
        return no.altura if no is not None else 0

    @property
    def altura(self) -> int:
        return self._altura(self._raiz)

    def _atualizar_altura(self, no: _No) -> None:
        no.altura = 1 + max(self._altura(no.esquerda), self._altura(no.direita))

    def _fator_balanceamento(self, no: _No) -> int:
        return self._altura(no.esquerda) - self._altura(no.direita)

    def _rotacao_direita(self, no: _No) -> _No:
        """Rotação simples à direita em torno do filho esquerdo."""
        nova_raiz = no.esquerda
        assert nova_raiz is not None
        no.esquerda = nova_raiz.direita
        nova_raiz.direita = no

        # Atualiza primeiro o nó que desceu, depois a nova raiz.
        self._atualizar_altura(no)
        self._atualizar_altura(nova_raiz)
        return nova_raiz

    def _rotacao_esquerda(self, no: _No) -> _No:
        """Rotação simples à esquerda em torno do filho direito."""
        nova_raiz = no.direita
        assert nova_raiz is not None
        no.direita = nova_raiz.esquerda
        nova_raiz.esquerda = no

        self._atualizar_altura(no)
        self._atualizar_altura(nova_raiz)
        return nova_raiz

    def _rebalancear(self, no: _No) -> _No:
        self._atualizar_altura(no)
        fator = self._fator_balanceamento(no)

        if fator > 1:
            assert no.esquerda is not None
            if self._fator_balanceamento(no.esquerda) < 0:
                # Caso esquerda-direita (LR): rotação dupla.
                no.esquerda = self._rotacao_esquerda(no.esquerda)
            # Caso esquerda-esquerda (LL), ou segunda etapa de LR.
            return self._rotacao_direita(no)

        if fator < -1:
            assert no.direita is not None
            if self._fator_balanceamento(no.direita) > 0:
                # Caso direita-esquerda (RL): rotação dupla.
                no.direita = self._rotacao_direita(no.direita)
            # Caso direita-direita (RR), ou segunda etapa de RL.
            return self._rotacao_esquerda(no)

        return no

    def inserir(self, prazo: date, id_tarefa: int) -> None:
        """Insere a chave; lança ValueError caso ela já exista."""
        chave = self._validar_chave(prazo, id_tarefa)
        self._raiz = self._inserir(self._raiz, chave)
        self._tamanho += 1

    def _inserir(self, no: _No | None, chave: Chave) -> _No:
        if no is None:
            return _No(chave)

        if chave < no.chave:
            no.esquerda = self._inserir(no.esquerda, chave)
        elif chave > no.chave:
            no.direita = self._inserir(no.direita, chave)
        else:
            raise ValueError(f"Chave já presente na AVL: {chave}")

        return self._rebalancear(no)

    def contem(self, prazo: date, id_tarefa: int) -> bool:
        """Busca exata de uma chave composta."""
        chave = self._validar_chave(prazo, id_tarefa)
        no = self._raiz
        while no is not None:
            if chave == no.chave:
                return True
            no = no.esquerda if chave < no.chave else no.direita
        return False

    def remover(self, prazo: date, id_tarefa: int) -> None:
        """Remove a chave e rebalanceia; lança KeyError se ausente."""
        chave = self._validar_chave(prazo, id_tarefa)
        self._raiz = self._remover(self._raiz, chave)
        self._tamanho -= 1

    def _remover(self, no: _No | None, chave: Chave) -> _No | None:
        if no is None:
            raise KeyError(chave)

        if chave < no.chave:
            no.esquerda = self._remover(no.esquerda, chave)
        elif chave > no.chave:
            no.direita = self._remover(no.direita, chave)
        else:
            if no.esquerda is None:
                return no.direita
            if no.direita is None:
                return no.esquerda

            # Dois filhos: substitui pela menor chave da subárvore direita.
            sucessor = no.direita
            while sucessor.esquerda is not None:
                sucessor = sucessor.esquerda
            no.chave = sucessor.chave
            no.direita = self._remover(no.direita, sucessor.chave)

        # Na volta da recursão, corrige todos os ancestrais afetados.
        return self._rebalancear(no)

    def em_ordem(self) -> list[Chave]:
        """Retorna as chaves em ordem crescente de prazo e ID."""
        return list(self._percorrer(self._raiz))

    def _percorrer(self, no: _No | None) -> Iterator[Chave]:
        if no is not None:
            yield from self._percorrer(no.esquerda)
            yield no.chave
            yield from self._percorrer(no.direita)

    def buscar_intervalo(self, inicio: date, fim: date) -> list[int]:
        """Retorna IDs com prazo no intervalo inclusivo, em ordem."""
        self._validar_data(inicio)
        self._validar_data(fim)
        if inicio > fim:
            raise ValueError("A data inicial não pode ser posterior à final.")

        resultado: list[int] = []

        def visitar(no: _No | None) -> None:
            if no is None:
                return
            prazo, id_tarefa = no.chave
            # A igualdade também visita os filhos: o mesmo prazo
            # pode aparecer dos dois lados devido ao desempate pelo ID.
            if prazo >= inicio:
                visitar(no.esquerda)
            if inicio <= prazo <= fim:
                resultado.append(id_tarefa)
            if prazo <= fim:
                visitar(no.direita)

        visitar(self._raiz)
        return resultado
