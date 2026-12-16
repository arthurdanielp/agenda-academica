import random
import unittest
from datetime import date

from estruturas.avl import ArvoreAVL
from estruturas.grafo import GrafoDirecionado
from estruturas.heap import HeapIndexada
from estruturas.tabela_hash import TabelaHash
from estruturas.trie import Trie


class TestGrafoDirecionado(unittest.TestCase):
    def setUp(self):
        self.status = TabelaHash[bool]()
        self.grafo = GrafoDirecionado(self.status.buscar)

    def cadastrar(self, *ids, concluido=False):
        for ident in ids:
            self.status.inserir(ident, concluido)
            self.grafo.adicionar_vertice(ident)

    def alterar_status(self, ident, concluido):
        self.grafo.validar_status(ident, concluido)
        self.status.inserir(ident, concluido)

    def verificar_arestas(self, esperadas):
        self.assertEqual(self.grafo.arestas(), sorted(esperadas))
        for ident in self.grafo.vertices():
            self.assertEqual(
                self.grafo.dependentes(ident),
                sorted(b for a, b in esperadas if a == ident),
            )
            self.assertEqual(
                self.grafo.dependencias(ident),
                sorted(a for a, b in esperadas if b == ident),
            )
        self.assertFalse(self.grafo.tem_ciclo())

    def test_vertices_e_relacoes(self):
        self.cadastrar(1, 2, 3, 4)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(1, 3)
        self.grafo.adicionar_dependencia(2, 4)
        self.assertEqual(len(self.grafo), 4)
        self.assertEqual(self.grafo.vertices(), [1, 2, 3, 4])
        self.verificar_arestas([(1, 2), (1, 3), (2, 4)])

    def test_dfs_caminhos_diretos_indiretos_e_desconectados(self):
        self.cadastrar(1, 2, 3, 4, 5)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(2, 3)
        self.grafo.adicionar_dependencia(4, 5)
        self.assertTrue(self.grafo.existe_caminho(1, 3))
        self.assertTrue(self.grafo.existe_caminho(1, 2))
        self.assertFalse(self.grafo.existe_caminho(3, 1))
        self.assertFalse(self.grafo.existe_caminho(1, 5))

    def test_ciclo_direto_e_indireto_sao_rejeitados(self):
        self.cadastrar(1, 2, 3)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(2, 3)
        with self.assertRaisesRegex(ValueError, "ciclo"):
            self.grafo.adicionar_dependencia(2, 1)
        with self.assertRaisesRegex(ValueError, "ciclo"):
            self.grafo.adicionar_dependencia(3, 1)
        self.verificar_arestas([(1, 2), (2, 3)])

    def test_dfs_nao_confunde_caminhos_convergentes_com_ciclo(self):
        self.cadastrar(1, 2, 3, 4)
        arestas = [(1, 2), (1, 3), (2, 4), (3, 4), (1, 4)]
        for a, b in arestas:
            self.grafo.adicionar_dependencia(a, b)
        self.verificar_arestas(arestas)
        with self.assertRaisesRegex(ValueError, "ciclo"):
            self.grafo.adicionar_dependencia(4, 1)
        self.verificar_arestas(arestas)

    def test_dfs_tres_estados_detecta_ciclo_em_componente_desconectado(self):
        # Simula um grafo inválido preexistente apenas para verificar
        # a DFS global. A interface pública nunca permite estas arestas.
        self.cadastrar(1, 2, 3, 4, 5)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(3, 4)
        self.grafo.adicionar_dependencia(4, 5)
        self.assertFalse(self.grafo.tem_ciclo())
        self.grafo._vertices.buscar(5).dependentes.append(3)
        self.grafo._vertices.buscar(3).dependencias.append(5)
        self.assertTrue(self.grafo.tem_ciclo())

    def test_cadeia_longa_sem_recursao(self):
        self.cadastrar(*range(1200))
        for ident in range(1199):
            self.grafo.adicionar_dependencia(ident, ident + 1)
        self.assertTrue(self.grafo.existe_caminho(0, 1199))
        self.assertFalse(self.grafo.tem_ciclo())
        with self.assertRaisesRegex(ValueError, "ciclo"):
            self.grafo.adicionar_dependencia(1199, 0)
        self.assertEqual(len(self.grafo.arestas()), 1199)

    def test_auto_dependencia_duplicata_e_ids_inexistentes(self):
        self.cadastrar(1, 2)
        self.grafo.adicionar_dependencia(1, 2)
        with self.assertRaises(ValueError):
            self.grafo.adicionar_dependencia(1, 1)
        with self.assertRaises(ValueError):
            self.grafo.adicionar_dependencia(1, 2)
        with self.assertRaises(ValueError):
            self.grafo.adicionar_vertice(1)
        with self.assertRaises(KeyError):
            self.grafo.adicionar_vertice(99)
        with self.assertRaises(KeyError):
            self.grafo.adicionar_dependencia(1, 99)
        with self.assertRaises(KeyError):
            self.grafo.adicionar_dependencia(99, 2)
        with self.assertRaises(KeyError):
            self.grafo.existe_caminho(99, 2)
        self.verificar_arestas([(1, 2)])

    def test_conclusao_exige_todos_os_prerequisitos(self):
        self.cadastrar(1, 2, 3)
        self.grafo.adicionar_dependencia(1, 3)
        self.grafo.adicionar_dependencia(2, 3)
        with self.assertRaisesRegex(ValueError, "não concluídos"):
            self.alterar_status(3, True)
        self.alterar_status(1, True)
        with self.assertRaisesRegex(ValueError, "não concluídos"):
            self.alterar_status(3, True)
        self.assertFalse(self.status.buscar(3))
        self.alterar_status(2, True)
        self.alterar_status(3, True)
        self.assertTrue(self.status.buscar(3))

    def test_conclusao_respeita_dependencias_indiretas(self):
        self.cadastrar(1, 2, 3)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(2, 3)
        with self.assertRaises(ValueError):
            self.alterar_status(2, True)
        with self.assertRaises(ValueError):
            self.alterar_status(3, True)
        for ident in (1, 2, 3):
            self.alterar_status(ident, True)
        self.assertTrue(all(self.status.buscar(i) for i in (1, 2, 3)))

    def test_adicionar_prerequisito_pendente_a_concluida_e_rejeitado(self):
        self.cadastrar(1)
        self.cadastrar(2, concluido=True)
        with self.assertRaisesRegex(ValueError, "concluída"):
            self.grafo.adicionar_dependencia(1, 2)
        self.verificar_arestas([])
        self.assertTrue(self.status.buscar(2))

        self.alterar_status(1, True)
        self.grafo.adicionar_dependencia(1, 2)
        self.verificar_arestas([(1, 2)])

    def test_reabertura_com_dependente_concluido_e_rejeitada(self):
        self.cadastrar(1, 2, concluido=True)
        self.grafo.adicionar_dependencia(1, 2)
        with self.assertRaisesRegex(ValueError, "Dependentes já concluídos"):
            self.alterar_status(1, False)
        self.assertTrue(self.status.buscar(1))
        self.alterar_status(2, False)
        self.alterar_status(1, False)
        self.assertFalse(self.status.buscar(1))
        self.assertFalse(self.status.buscar(2))

    def test_exclusao_restrita_preserva_todas_as_relacoes(self):
        self.cadastrar(1, 2, 3)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.adicionar_dependencia(2, 3)
        with self.assertRaisesRegex(ValueError, "dependentes"):
            self.grafo.remover_vertice(1)
        with self.assertRaisesRegex(ValueError, "dependentes"):
            self.grafo.remover_vertice(2)
        self.assertEqual(self.grafo.vertices(), [1, 2, 3])
        self.verificar_arestas([(1, 2), (2, 3)])

        self.grafo.remover_dependencia(1, 2)
        self.grafo.remover_vertice(1)
        self.status.remover(1)
        self.assertEqual(self.grafo.vertices(), [2, 3])
        self.verificar_arestas([(2, 3)])

    def test_excluir_folha_limpa_relacoes_de_entrada(self):
        self.cadastrar(1, 2, 3)
        self.grafo.adicionar_dependencia(1, 3)
        self.grafo.adicionar_dependencia(2, 3)
        self.grafo.remover_vertice(3)
        self.status.remover(3)
        self.assertEqual(self.grafo.vertices(), [1, 2])
        self.verificar_arestas([])
        self.grafo.remover_vertice(1)
        self.grafo.remover_vertice(2)
        self.assertEqual(len(self.grafo), 0)
        self.assertFalse(self.grafo.tem_ciclo())

    def test_remover_relacao_libera_conclusao_e_nao_exclui_tarefas(self):
        self.cadastrar(1, 2)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.remover_dependencia(1, 2)
        self.alterar_status(2, True)
        self.assertTrue(self.status.buscar(2))
        self.verificar_arestas([])
        self.assertEqual(self.grafo.vertices(), [1, 2])
        with self.assertRaises(KeyError):
            self.grafo.remover_dependencia(1, 2)
        with self.assertRaises(KeyError):
            self.grafo.remover_vertice(99)
        with self.assertRaises(KeyError):
            self.grafo.validar_status(99, True)

    def test_resultados_independentes(self):
        self.cadastrar(1, 2)
        self.grafo.adicionar_dependencia(1, 2)
        self.grafo.dependentes(1).clear()
        self.grafo.dependencias(2).append(99)
        self.grafo.vertices().clear()
        self.grafo.arestas().clear()
        self.verificar_arestas([(1, 2)])

    def test_varias_arestas_com_referencia_de_alcance(self):
        rng = random.Random(42)
        self.cadastrar(*range(35))
        esperadas = []
        for _ in range(250):
            a, b = rng.sample(range(35), 2)
            if (a, b) in esperadas:
                self.grafo.remover_dependencia(a, b)
                esperadas.remove((a, b))
            else:
                # Referência de alcance por busca em largura (BFS).
                visitados = [b]
                for atual in visitados:
                    for origem, destino in esperadas:
                        if origem == atual and destino not in visitados:
                            visitados.append(destino)
                if a in visitados:
                    with self.assertRaisesRegex(ValueError, "ciclo"):
                        self.grafo.adicionar_dependencia(a, b)
                else:
                    self.grafo.adicionar_dependencia(a, b)
                    esperadas.append((a, b))
            self.verificar_arestas(esperadas)

    def test_integracao_com_todas_as_estruturas_anteriores(self):
        # Representa dados originais: (título, prioridade, prazo, concluída).
        tarefas = TabelaHash()
        heap = HeapIndexada(lambda ident: tarefas.buscar(ident)[1:3])
        avl = ArvoreAVL()
        trie = Trie()
        grafo = GrafoDirecionado(lambda ident: tarefas.buscar(ident)[3])
        prazo = date(2026, 12, 20)

        for ident, titulo in ((1, "Pesquisa"), (2, "Relatório")):
            tarefas.inserir(ident, (titulo, 2, prazo, False))
            heap.inserir(ident)
            avl.inserir(prazo, ident)
            trie.inserir(titulo, ident)
            grafo.adicionar_vertice(ident)

        grafo.adicionar_dependencia(1, 2)
        with self.assertRaises(ValueError):
            grafo.validar_status(2, True)
        with self.assertRaises(ValueError):
            grafo.validar_exclusao(1)
        self.assertEqual(len(tarefas), 2)
        self.assertEqual(len(heap), 2)
        self.assertEqual(len(avl), 2)
        self.assertEqual(len(trie), 2)

        # Conclusão remove apenas da fila de prioridades.
        for ident in (1, 2):
            grafo.validar_status(ident, True)
            tarefas.inserir(ident, (*tarefas.buscar(ident)[:3], True))
            heap.remover(ident)
        self.assertEqual(len(heap), 0)
        self.assertEqual(grafo.dependencias(2), [1])

        # Exclusão de um dependente libera a exclusão do pré-requisito.
        for ident in (2, 1):
            grafo.validar_exclusao(ident)
            grafo.remover_vertice(ident)
            titulo = tarefas.buscar(ident)[0]
            avl.remover(prazo, ident)
            trie.remover(titulo, ident)
            tarefas.remover(ident)

        self.assertEqual(len(tarefas), 0)
        self.assertEqual(len(avl), 0)
        self.assertEqual(len(trie), 0)
        self.assertEqual(len(grafo), 0)


if __name__ == "__main__":
    unittest.main()
