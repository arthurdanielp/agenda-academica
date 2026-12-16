"""Grafo direcionado de pré-requisitos, com detecção de ciclos por DFS."""

from __future__ import annotations

from typing import Callable, Iterator

from .tabela_hash import TabelaHash


class _Vertice:
    __slots__ = ("dependencias", "dependentes")

    def __init__(self) -> None:
        self.dependencias: list[int] = []
        self.dependentes: list[int] = []


class GrafoDirecionado:
    """DAG de tarefas. A aresta A -> B significa que B depende de A.

    O grafo guarda somente IDs e listas de adjacência (direta e inversa).
    A função esta_concluida(id) deve consultar os dados originais da tarefa
    e devolver um bool, lançando KeyError quando a tarefa não existir.

    O gerenciador deve validar alterações de status antes de modificar
    a fonte de dados. O grafo não armazena nem altera o status das tarefas.
    """

    def __init__(self, esta_concluida: Callable[[int], bool]) -> None:
        self._vertices = TabelaHash[_Vertice]()
        self._esta_concluida = esta_concluida

    def __len__(self) -> int:
        return len(self._vertices)

    def contem(self, id_tarefa: int) -> bool:
        return self._vertices.contem(id_tarefa)

    def _concluida(self, id_tarefa: int) -> bool:
        resultado = self._esta_concluida(id_tarefa)
        if type(resultado) is not bool:
            raise TypeError("A fonte de status deve retornar um booleano.")
        return resultado

    def adicionar_vertice(self, id_tarefa: int) -> None:
        """Cadastra um ID já existente na fonte de tarefas."""
        if self.contem(id_tarefa):
            raise ValueError(f"O vértice {id_tarefa} já existe.")
        self._concluida(id_tarefa)
        self._vertices.inserir(id_tarefa, _Vertice())

    def vertices(self) -> list[int]:
        """Retorna uma lista independente com os IDs em ordem crescente."""
        return sorted(ident for ident, _ in self._vertices.itens())

    def dependencias(self, id_tarefa: int) -> list[int]:
        """Retorna os pré-requisitos diretos de uma tarefa."""
        return sorted(self._vertices.buscar(id_tarefa).dependencias)

    def dependentes(self, id_tarefa: int) -> list[int]:
        """Retorna as tarefas que dependem diretamente de um ID."""
        return sorted(self._vertices.buscar(id_tarefa).dependentes)

    def arestas(self) -> list[tuple[int, int]]:
        """Retorna pares (pré-requisito, dependente), ordenados."""
        return sorted(
            (origem, destino)
            for origem, vertice in self._vertices.itens()
            for destino in vertice.dependentes
        )

    def percorrer_dfs(self, origem: int) -> Iterator[int]:
        """Percorre os vértices alcançáveis na ordem da DFS real."""
        self._vertices.buscar(origem)
        visitados = TabelaHash[None]()
        visitados.inserir(origem, None)
        pilha = [origem]

        while pilha:
            atual = pilha.pop()
            yield atual
            for vizinho in self._vertices.buscar(atual).dependentes:
                if not visitados.contem(vizinho):
                    visitados.inserir(vizinho, None)
                    pilha.append(vizinho)

    def existe_caminho(self, origem: int, destino: int) -> bool:
        """DFS iterativa: verifica se destino é alcançável a partir de origem."""
        self._vertices.buscar(destino)
        return any(atual == destino for atual in self.percorrer_dfs(origem))

    def adicionar_dependencia(self, prerequisito: int, dependente: int) -> None:
        """Insere a aresta após validar existência, status e ausência de ciclo."""
        origem = self._vertices.buscar(prerequisito)
        destino = self._vertices.buscar(dependente)

        if prerequisito == dependente:
            raise ValueError("Uma tarefa não pode depender de si mesma.")
        if dependente in origem.dependentes:
            raise ValueError("Esta dependência já existe.")

        # Se B já alcança A, acrescentar A -> B fecha um ciclo.
        if self.existe_caminho(dependente, prerequisito):
            raise ValueError(
                f"A dependência {prerequisito} -> {dependente} formaria um ciclo."
            )

        if self._concluida(dependente) and not self._concluida(prerequisito):
            raise ValueError(
                "Uma tarefa concluída não pode receber um pré-requisito não concluído."
            )

        # Alterações só são feitas após todas as validações.
        origem.dependentes.append(dependente)
        destino.dependencias.append(prerequisito)

    def remover_dependencia(self, prerequisito: int, dependente: int) -> None:
        """Remove a relação, não as tarefas. Lança KeyError se ausente."""
        origem = self._vertices.buscar(prerequisito)
        destino = self._vertices.buscar(dependente)

        if dependente not in origem.dependentes:
            raise KeyError((prerequisito, dependente))

        origem.dependentes.remove(dependente)
        destino.dependencias.remove(prerequisito)

    def validar_exclusao(self, id_tarefa: int) -> None:
        """Impede a exclusão de uma tarefa que ainda possui dependentes."""
        dependentes = self.dependentes(id_tarefa)
        if dependentes:
            raise ValueError(
                f"A tarefa {id_tarefa} possui dependentes: {dependentes}. "
                "Remova as relações antes de excluí-la."
            )

    def remover_vertice(self, id_tarefa: int) -> None:
        """Exclusão restrita; limpa as relações de entrada do vértice."""
        self.validar_exclusao(id_tarefa)
        vertice = self._vertices.buscar(id_tarefa)
        for prerequisito in vertice.dependencias:
            self._vertices.buscar(prerequisito).dependentes.remove(id_tarefa)

        self._vertices.remover(id_tarefa)

    def validar_status(self, id_tarefa: int, novo_concluido: bool) -> None:
        """Valida uma mudança de status sem alterar a fonte de dados.

        True representa concluída; False representa qualquer estado
        não concluído (pendente ou em andamento).
        """
        if type(novo_concluido) is not bool:
            raise TypeError("novo_concluido deve ser um booleano.")
        vertice = self._vertices.buscar(id_tarefa)

        if novo_concluido:
            pendentes = sorted(
                ident for ident in vertice.dependencias if not self._concluida(ident)
            )
            if pendentes:
                raise ValueError(f"Pré-requisitos ainda não concluídos: {pendentes}.")
        else:
            concluidos = sorted(
                ident for ident in vertice.dependentes if self._concluida(ident)
            )
            if concluidos:
                raise ValueError(f"Dependentes já concluídos: {concluidos}.")

    def tem_ciclo(self) -> bool:
        """Verifica o grafo inteiro por DFS com três estados.

        Ausente na hash = não visitado; 1 = em processamento;
        2 = finalizado. Aresta para um vértice em processamento é
        uma aresta de retorno e demonstra a existência de ciclo.
        """
        estados = TabelaHash[int]()

        for origem, _ in self._vertices.itens():
            if estados.contem(origem):
                continue

            estados.inserir(origem, 1)
            pilha: list[tuple[int, Iterator[int]]] = [
                (origem, iter(self._vertices.buscar(origem).dependentes))
            ]

            while pilha:
                atual, vizinhos = pilha[-1]
                try:
                    vizinho = next(vizinhos)
                except StopIteration:
                    estados.inserir(atual, 2)
                    pilha.pop()
                    continue

                if not estados.contem(vizinho):
                    estados.inserir(vizinho, 1)
                    pilha.append(
                        (vizinho, iter(self._vertices.buscar(vizinho).dependentes))
                    )
                elif estados.buscar(vizinho) == 1:
                    return True

        return False
