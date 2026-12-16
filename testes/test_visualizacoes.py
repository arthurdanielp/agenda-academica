"""Snapshots reais, não modificáveis e independentes do armazenamento."""
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from datetime import date, timedelta
from pathlib import Path

from modelos.tarefa import Status
from servicos.gerenciador import GerenciadorTarefas


class TestVisualizacoes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arquivo = Path(self.tmp.name) / "tarefas.json"
        self.g = GerenciadorTarefas(self.arquivo)
        self.dia = date(2026, 12, 16)

    def criar(self, titulo, **kwargs):
        return self.g.criar(titulo, "ABABABC", "ED II", "Trabalho", kwargs.pop("prazo", self.dia), **kwargs)

    def test_inicio_vazio(self):
        self.assertFalse(self.arquivo.exists())
        self.assertEqual(self.g.visualizar_hash().tamanho, 0)
        self.assertIsNone(self.g.visualizar_avl().raiz)
        self.assertIsNone(self.g.visualizar_trie().raiz)
        self.assertEqual(self.g.visualizar_heap().vetor, ())
        self.assertEqual(self.g.visualizar_grafo().arestas, ())
        self.assertFalse(self.arquivo.exists())

    def test_hash_real_apos_rehash(self):
        tarefas = [self.criar(f"Tarefa {i}") for i in range(31)]
        v = self.g.visualizar_hash()
        self.assertGreater(v.capacidade, 16)
        self.assertEqual(v.tamanho, len(tarefas))
        self.assertAlmostEqual(v.fator_carga, len(tarefas)/v.capacidade)
        self.assertEqual({i for b in v.buckets for i, _ in b}, {t.id for t in tarefas})
        for indice, bucket in enumerate(v.buckets):
            for ident, titulo in bucket:
                self.assertEqual(ident % v.capacidade, indice)
                self.assertEqual(titulo, self.g.buscar(ident).titulo)

    def test_avl_heap_e_trie(self):
        a = self.criar("Árvore", prioridade=3)
        b = self.criar("arvore", prioridade=1)
        c = self.criar("Apresentação", status=Status.CONCLUIDA)
        avl = self.g.visualizar_avl()
        self.assertEqual({n.id for n in avl.nos}, {a.id,b.id,c.id})
        self.assertEqual(avl.raiz,b.id)
        heap = self.g.visualizar_heap()
        self.assertEqual(heap.vetor[0], b.id)
        self.assertEqual(dict(heap.posicoes), {ident:i for i,ident in enumerate(heap.vetor)})
        self.assertNotIn(c.id, heap.vetor)
        terminal = [n for n in self.g.visualizar_trie().nos if n.detalhes == f"IDs: {a.id}, {b.id}"]
        self.assertEqual(len(terminal),1)
        self.g.editar(a.id, prioridade=1, prazo=self.dia-timedelta(days=1), titulo="Novo")
        self.assertEqual(self.g.visualizar_heap().vetor[0],a.id)
        # O snapshot anterior não mudou.
        self.assertEqual(heap.vetor[0],b.id)
        self.assertEqual(self.g.buscar_prefixo("arv"),[b])

    def test_consultas_imutaveis_e_sem_persistencia(self):
        a = self.criar("Revisão")
        b = self.criar("Prova", dependencias=[a.id])
        antes = self.arquivo.read_bytes()
        v = self.g.visualizar_hash()
        with self.assertRaises(FrozenInstanceError):
            v.tamanho = 0
        with self.assertRaises(TypeError):
            v.buckets[0] = ()
        avl = self.g.visualizar_avl()
        with self.assertRaises(FrozenInstanceError):
            avl.nos[0].id = 99
        grafo = self.g.visualizar_grafo()
        self.assertEqual(grafo.arestas, ((a.id,b.id),))
        with self.assertRaises(FrozenInstanceError):
            grafo.tarefas[0].titulo = "alterado"
        self.assertEqual(self.g.demonstrar_dfs(a.id), (a.id,b.id))
        kmp = self.g.demonstrar_kmp(a.id,"descricao","ABABC")
        self.assertTrue(kmp.encontrou)
        self.assertEqual(kmp.lps,(0,0,1,2,0))
        self.assertEqual(kmp.total,len(kmp.passos))
        self.g.visualizar_trie()
        self.g.visualizar_heap()
        self.g.listar_prioridades()
        self.assertEqual(self.arquivo.read_bytes(), antes)
        self.assertEqual(self.g.buscar(a.id),a)


if __name__ == "__main__":
    unittest.main()
