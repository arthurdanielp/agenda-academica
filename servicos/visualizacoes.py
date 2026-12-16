"""Representações imutáveis dos índices. Não expõe nenhum nó real."""

from __future__ import annotations
from dataclasses import dataclass
from modelos.tarefa import Tarefa


@dataclass(frozen=True, slots=True)
class NoVisual:
    id: int
    linhas: tuple[str, ...]
    filhos: tuple[int | None, ...]
    detalhes: str = ""


@dataclass(frozen=True, slots=True)
class ArvoreVisual:
    nos: tuple[NoVisual, ...]
    raiz: int | None
    resumo: str


@dataclass(frozen=True, slots=True)
class HashVisual:
    capacidade: int
    tamanho: int
    fator_carga: float
    buckets: tuple[tuple[tuple[int, str], ...], ...]


@dataclass(frozen=True, slots=True)
class HeapVisual:
    arvore: ArvoreVisual
    vetor: tuple[int, ...]
    posicoes: tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class GrafoVisual:
    tarefas: tuple[Tarefa, ...]
    arestas: tuple[tuple[int, int], ...]


@dataclass(frozen=True, slots=True)
class KMPVisual:
    texto: str
    padrao: str
    lps: tuple[int, ...]
    encontrou: bool
    passos: tuple[tuple[int, int, int, int, str], ...]
    total: int


def hash_visual(estado) -> HashVisual:
    tabela = estado.tarefas
    buckets = []
    for primeiro in tabela._buckets:
        atual = primeiro
        cadeia = []
        while atual is not None:
            cadeia.append((atual.chave, atual.valor.titulo))
            atual = atual.proximo
        buckets.append(tuple(cadeia))
    return HashVisual(tabela.capacidade, len(tabela), tabela.fator_carga, tuple(buckets))


def avl_visual(estado) -> ArvoreVisual:
    arvore = estado.avl
    nos = []

    def visitar(no):
        if no is None:
            return None
        prazo, ident = no.chave
        esquerdo = visitar(no.esquerda)
        direito = visitar(no.direita)
        fator = (no.esquerda.altura if no.esquerda else 0) - (no.direita.altura if no.direita else 0)
        nos.append(NoVisual(
            ident, (prazo.strftime("%d/%m/%Y"), f"ID {ident}", f"h={no.altura}  FB={fator:+d}"),
            (esquerdo, direito), estado.tarefas.buscar(ident).titulo,
        ))
        return ident

    raiz = visitar(arvore._raiz)
    return ArvoreVisual(tuple(nos), raiz, f"{len(arvore)} nós • altura {arvore.altura}")


def heap_visual(estado) -> HeapVisual:
    heap = estado.heap
    vetor = heap.ids()
    nos = []
    for i, ident in enumerate(vetor):
        tarefa = estado.tarefas.buscar(ident)
        filhos = tuple(j if j < len(vetor) else None for j in (2*i+1, 2*i+2))
        nos.append(NoVisual(i, (f"ID {ident}", f"P{tarefa.prioridade} · {tarefa.prazo:%d/%m}", f"posição {i}"), filhos, tarefa.titulo))
    arvore = ArvoreVisual(tuple(nos), 0 if nos else None, f"{len(nos)} tarefas não concluídas")
    return HeapVisual(arvore, vetor, tuple(sorted(heap._posicoes.itens())))


def trie_visual(estado) -> ArvoreVisual:
    trie = estado.trie
    if not len(trie):
        return ArvoreVisual((), None, "0 títulos indexados")
    nos = []
    pilha = [(0, trie._raiz)]
    contador = 1
    while pilha:
        ident, no = pilha.pop()
        filhos = []
        for filho in no.filhos:
            filhos.append(contador)
            pilha.append((contador, filho))
            contador += 1
        ids = tuple(sorted(no.ids or ()))
        caractere = "raiz" if ident == 0 else ("␣" if no.caractere == " " else no.caractere)
        linhas = (caractere,) + ((f"{len(ids)} ID(s)",) if ids else ())
        detalhes = "IDs: " + ", ".join(map(str, ids)) if ids else "Nó não terminal"
        nos.append(NoVisual(ident, linhas, tuple(filhos), detalhes))
    return ArvoreVisual(tuple(nos), 0, f"{len(nos)} nós • {len(trie)} associações")


def grafo_visual(estado) -> GrafoVisual:
    return GrafoVisual(tuple(estado.tarefas.buscar(i) for i in estado.grafo.vertices()), tuple(estado.grafo.arestas()))
