"""CRUD incremental e coordenação das estruturas acadêmicas."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path
from threading import RLock
from typing import Callable, Iterable, TypeVar

from estruturas.avl import ArvoreAVL
from estruturas.grafo import GrafoDirecionado
from estruturas.heap import HeapIndexada
from estruturas.kmp import buscar_tarefas
from estruturas.normalizacao import normalizar_texto
from estruturas.tabela_hash import TabelaHash
from estruturas.trie import Trie
from modelos.tarefa import Status, Tarefa
from servicos.persistencia import DadosPersistidos, ErroPersistencia, PersistenciaJSON

R = TypeVar("R")


class ErroRecuperacao(RuntimeError):
    """O último estado válido não pôde ser recuperado; operações bloqueadas."""


class _Estado:
    """Índices privados. Somente a hash principal contém objetos Tarefa."""

    def __init__(self) -> None:
        self.tarefas = TabelaHash[Tarefa]()
        self.avl = ArvoreAVL()
        self.trie = Trie()
        self.heap = HeapIndexada(self.chave_heap)
        self.grafo = GrafoDirecionado(self.esta_concluida)
        self.proximo_id = 1

    def chave_heap(self, ident: int) -> tuple[int, date]:
        tarefa = self.tarefas.buscar(ident)
        return tarefa.prioridade, tarefa.prazo

    def esta_concluida(self, ident: int) -> bool:
        return self.tarefas.buscar(ident).concluida

    def cadastrar(self, tarefa: Tarefa) -> None:
        ident = tarefa.id
        if self.tarefas.contem(ident):
            raise ValueError(f"ID duplicado: {ident}.")
        self.tarefas.inserir(ident, tarefa)
        self.avl.inserir(tarefa.prazo, ident)
        self.trie.inserir(tarefa.titulo, ident)
        self.grafo.adicionar_vertice(ident)
        if not tarefa.concluida:
            self.heap.inserir(ident)

    def dados(self) -> DadosPersistidos:
        return DadosPersistidos(
            self.proximo_id,
            tuple(tarefa for _, tarefa in self.tarefas.itens()),
            tuple(self.grafo.arestas()),
        )

    @classmethod
    def reconstruir(cls, dados: DadosPersistidos | None) -> _Estado:
        estado = cls()
        if dados is None:
            return estado

        try:
            for tarefa in dados.tarefas:
                estado.cadastrar(tarefa)
            if dados.proximo_id <= max((t.id for t in dados.tarefas), default=0):
                raise ValueError("O próximo ID deve ser maior que todos os IDs já cadastrados.")
            for prerequisito, dependente in dados.arestas:
                estado.grafo.adicionar_dependencia(prerequisito, dependente)
        except (ValueError, KeyError, TypeError) as erro:
            raise ErroPersistencia(f"Inconsistência nos dados persistidos: {erro}") from erro

        estado.proximo_id = dados.proximo_id
        return estado


class GerenciadorTarefas:
    """Fonte única de alterações: valida, atualiza índices e confirma JSON.

    Uma operação bem-sucedida não reconstrói as estruturas. Se falhar
    antes do commit, o último JSON válido é carregado e os índices são
    reconstruídos. Suporta uma instância do programa por arquivo.
    """

    _CAMPOS_EDITAVEIS = (
        "titulo", "descricao", "disciplina", "tipo", "prazo", "prioridade", "status"
    )

    def __init__(self, caminho: str | Path | None = None) -> None:
        self._lock = RLock()
        self._persistencia = PersistenciaJSON(caminho)
        self._indisponivel = False
        dados = self._persistencia.carregar()
        self._estado = _Estado.reconstruir(dados)
        self._arquivo_confirmado = dados is not None

    def _verificar_disponivel(self) -> None:
        if self._indisponivel:
            raise ErroRecuperacao("O sistema está bloqueado. Reinicie após restaurar os dados.")

    def _executar(self, operacao: Callable[[], R]) -> R:
        """Chamada sob o lock, após validações prévias do estado final."""
        try:
            resultado = operacao()
            self._persistencia.salvar(self._estado.dados())
        except Exception:
            try:
                dados = self._persistencia.carregar()
                if dados is None and self._arquivo_confirmado:
                    raise ErroPersistencia("O último arquivo confirmado desapareceu.")
                self._estado = _Estado.reconstruir(dados)
            except Exception as erro:
                self._indisponivel = True
                raise ErroRecuperacao(
                    "Falha na recuperação. Nenhuma outra operação será permitida."
                ) from erro
            raise
        self._arquivo_confirmado = True
        return resultado

    @staticmethod
    def _ids_dependencias(dependencias: Iterable[int]) -> list[int]:
        ids: list[int] = []
        for ident in dependencias:
            if type(ident) is not int or ident < 1:
                raise ValueError("IDs de dependência devem ser inteiros positivos.")
            if ident in ids:
                raise ValueError(f"Dependência duplicada: {ident}.")
            ids.append(ident)
        return sorted(ids)

    def _validar_estado_final(
        self, tarefa: Tarefa, deps: list[int], anterior: Tarefa | None = None
    ) -> None:
        """Confere o status e as relações pretendidas antes de mutar índices."""
        estado = self._estado
        antigas = estado.grafo.dependencias(tarefa.id) if anterior is not None else []
        for prerequisito in deps:
            if prerequisito == tarefa.id:
                raise ValueError("Uma tarefa não pode depender de si mesma.")
            outra = estado.tarefas.buscar(prerequisito)
            if tarefa.concluida and not outra.concluida:
                raise ValueError(f"Pré-requisito {prerequisito} ainda não concluído.")
            # Em um DAG, remover arestas de entrada da tarefa não muda
            # o alcance de suas arestas de saída. Todas as novas arestas
            # são de entrada, de modo que a verificação é válida para o conjunto.
            if anterior is not None and prerequisito not in antigas:
                if estado.grafo.existe_caminho(tarefa.id, prerequisito):
                    raise ValueError(f"A dependência {prerequisito} -> {tarefa.id} formaria um ciclo.")

        if anterior is not None and not tarefa.concluida:
            concluidos = [
                ident for ident in estado.grafo.dependentes(tarefa.id)
                if estado.esta_concluida(ident)
            ]
            if concluidos:
                raise ValueError(f"Dependentes já concluídos: {concluidos}.")

    def criar(
        self,
        titulo: str,
        descricao: str,
        disciplina: str,
        tipo: str,
        prazo: date,
        prioridade: int = 2,
        status: Status | str = Status.PENDENTE,
        dependencias: Iterable[int] = (),
    ) -> Tarefa:
        with self._lock:
            self._verificar_disponivel()
            estado = self._estado
            tarefa = Tarefa(estado.proximo_id, titulo, descricao, disciplina, tipo, prazo, prioridade, status)
            deps = self._ids_dependencias(dependencias)
            self._validar_estado_final(tarefa, deps)

            def aplicar() -> Tarefa:
                estado.cadastrar(tarefa)
                for prerequisito in deps:
                    estado.grafo.adicionar_dependencia(prerequisito, tarefa.id)
                estado.proximo_id += 1
                return tarefa

            return self._executar(aplicar)

    def editar(
        self, ident: int, *, dependencias: Iterable[int] | None = None, **alteracoes
    ) -> Tarefa:
        """Edita os campos informados; dependencias=None mantém as existentes."""
        with self._lock:
            self._verificar_disponivel()
            estado = self._estado
            anterior = estado.tarefas.buscar(ident)
            for campo in alteracoes:
                if campo not in self._CAMPOS_EDITAVEIS:
                    raise ValueError(f"Campo não editável: {campo}.")
            nova = replace(anterior, **alteracoes)
            antigas = estado.grafo.dependencias(ident)
            novas = antigas if dependencias is None else self._ids_dependencias(dependencias)
            if nova == anterior and novas == antigas:
                return anterior

            if nova.status != anterior.status or novas != antigas:
                self._validar_estado_final(nova, novas, anterior)

            remover_deps = [i for i in antigas if i not in novas]
            adicionar_deps = [i for i in novas if i not in antigas]
            prazo_mudou = anterior.prazo != nova.prazo
            titulo_mudou = normalizar_texto(anterior.titulo) != normalizar_texto(nova.titulo)
            chave_heap_mudou = prazo_mudou or anterior.prioridade != nova.prioridade

            def aplicar() -> Tarefa:
                for prerequisito in remover_deps:
                    estado.grafo.remover_dependencia(prerequisito, ident)
                if titulo_mudou:
                    estado.trie.remover(anterior.titulo, ident)
                if prazo_mudou:
                    estado.avl.remover(anterior.prazo, ident)
                if not anterior.concluida and nova.concluida:
                    estado.heap.remover(ident)

                if nova != anterior:
                    estado.tarefas.inserir(ident, nova)

                if titulo_mudou:
                    estado.trie.inserir(nova.titulo, ident)
                if prazo_mudou:
                    estado.avl.inserir(nova.prazo, ident)
                if anterior.concluida and not nova.concluida:
                    estado.heap.inserir(ident)
                elif not anterior.concluida and not nova.concluida and chave_heap_mudou:
                    estado.heap.atualizar(ident)
                for prerequisito in adicionar_deps:
                    estado.grafo.adicionar_dependencia(prerequisito, ident)
                if nova.status != anterior.status:
                    estado.grafo.validar_status(ident, nova.concluida)
                return nova

            return self._executar(aplicar)

    def excluir(self, ident: int) -> Tarefa:
        with self._lock:
            self._verificar_disponivel()
            estado = self._estado
            tarefa = estado.tarefas.buscar(ident)
            estado.grafo.validar_exclusao(ident)

            def aplicar() -> Tarefa:
                estado.grafo.remover_vertice(ident)
                estado.avl.remover(tarefa.prazo, ident)
                estado.trie.remover(tarefa.titulo, ident)
                if not tarefa.concluida:
                    estado.heap.remover(ident)
                estado.tarefas.remover(ident)
                return tarefa

            return self._executar(aplicar)

    def adicionar_dependencia(self, prerequisito: int, dependente: int) -> Tarefa:
        with self._lock:
            self._verificar_disponivel()
            atuais = self._estado.grafo.dependencias(dependente)
            if prerequisito in atuais:
                raise ValueError("Esta dependência já existe.")
            return self.editar(dependente, dependencias=(*atuais, prerequisito))

    def remover_dependencia(self, prerequisito: int, dependente: int) -> Tarefa:
        with self._lock:
            self._verificar_disponivel()
            atuais = self._estado.grafo.dependencias(dependente)
            if type(prerequisito) is not int or prerequisito not in atuais:
                raise KeyError((prerequisito, dependente))
            return self.editar(dependente, dependencias=[i for i in atuais if i != prerequisito])

    # Consultas não alteram nem salvam dados.
    def buscar(self, ident: int) -> Tarefa:
        with self._lock:
            self._verificar_disponivel()
            return self._estado.tarefas.buscar(ident)

    def listar(self) -> list[Tarefa]:
        """Ordenação cronológica fornecida pela AVL."""
        with self._lock:
            self._verificar_disponivel()
            return [self._estado.tarefas.buscar(i) for _, i in self._estado.avl.em_ordem()]

    def buscar_intervalo(self, inicio: date, fim: date) -> list[Tarefa]:
        with self._lock:
            self._verificar_disponivel()
            ids = self._estado.avl.buscar_intervalo(inicio, fim)
            return [self._estado.tarefas.buscar(i) for i in ids]

    def buscar_prefixo(self, prefixo: str) -> list[Tarefa]:
        with self._lock:
            self._verificar_disponivel()
            return [self._estado.tarefas.buscar(i) for i in self._estado.trie.buscar_prefixo(prefixo)]

    def buscar_titulo(self, titulo: str) -> list[Tarefa]:
        with self._lock:
            self._verificar_disponivel()
            return [self._estado.tarefas.buscar(i) for i in self._estado.trie.buscar_titulo(titulo)]

    def buscar_conteudo(self, termo: str) -> list[Tarefa]:
        with self._lock:
            self._verificar_disponivel()
            registros = (
                (i, tarefa.titulo, tarefa.descricao)
                for i, tarefa in self._estado.tarefas.itens()
            )
            return [self._estado.tarefas.buscar(i) for i in buscar_tarefas(termo, registros)]

    def mais_prioritaria(self) -> Tarefa | None:
        with self._lock:
            self._verificar_disponivel()
            if not len(self._estado.heap):
                return None
            return self._estado.tarefas.buscar(self._estado.heap.consultar_minimo())

    def fila_prioridades(self) -> list[Tarefa]:
        """Representação da heap, em ordem de vetor (não ordenação global)."""
        with self._lock:
            self._verificar_disponivel()
            return [self._estado.tarefas.buscar(i) for i in self._estado.heap.ids()]

    def dependencias(self, ident: int) -> list[int]:
        with self._lock:
            self._verificar_disponivel()
            return self._estado.grafo.dependencias(ident)

    def dependentes(self, ident: int) -> list[int]:
        with self._lock:
            self._verificar_disponivel()
            return self._estado.grafo.dependentes(ident)

    def arestas(self) -> list[tuple[int, int]]:
        with self._lock:
            self._verificar_disponivel()
            return self._estado.grafo.arestas()

    # Representações imutáveis para fins didáticos, sem referências a nós.
    def visualizar_hash(self):
        from servicos.visualizacoes import hash_visual
        with self._lock:
            self._verificar_disponivel()
            return hash_visual(self._estado)

    def visualizar_avl(self):
        from servicos.visualizacoes import avl_visual
        with self._lock:
            self._verificar_disponivel()
            return avl_visual(self._estado)

    def visualizar_heap(self):
        from servicos.visualizacoes import heap_visual
        with self._lock:
            self._verificar_disponivel()
            return heap_visual(self._estado)

    def visualizar_trie(self):
        from servicos.visualizacoes import trie_visual
        with self._lock:
            self._verificar_disponivel()
            return trie_visual(self._estado)

    def visualizar_grafo(self):
        from servicos.visualizacoes import grafo_visual
        with self._lock:
            self._verificar_disponivel()
            return grafo_visual(self._estado)

    def demonstrar_dfs(self, origem: int) -> tuple[int, ...]:
        with self._lock:
            self._verificar_disponivel()
            return tuple(self._estado.grafo.percorrer_dfs(origem))

    def demonstrar_kmp(self, ident: int, campo: str, termo: str):
        from estruturas.kmp import KMP
        from servicos.visualizacoes import KMPVisual
        with self._lock:
            self._verificar_disponivel()
            tarefa = self._estado.tarefas.buscar(ident)
            if campo not in ("titulo", "descricao"):
                raise ValueError("Selecione título ou descrição.")
            busca = KMP(termo)
            texto, encontrado, passos, total = busca.demonstrar(getattr(tarefa, campo))
            return KMPVisual(texto, busca.padrao, busca.lps, encontrado, passos, total)

    def listar_prioridades(self) -> list[Tarefa]:
        """Cópia ordenada por prioridade, prazo e ID; não modifica a heap real."""
        with self._lock:
            self._verificar_disponivel()
            return sorted(
                (self._estado.tarefas.buscar(i) for i in self._estado.heap.ids()),
                key=lambda t: (t.prioridade, t.prazo, t.id),
            )
