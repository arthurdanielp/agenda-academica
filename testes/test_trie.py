import random
import unittest
from datetime import date

from estruturas.avl import ArvoreAVL
from estruturas.heap import HeapIndexada
from estruturas.normalizacao import normalizar_texto
from estruturas.tabela_hash import TabelaHash
from estruturas.trie import Trie


class TestTrie(unittest.TestCase):
    def setUp(self):
        self.trie = Trie()

    def test_normalizacao_unicode(self):
        self.assertEqual(normalizar_texto("AÇÃO, PROVA E Revisão"), "acao, prova e revisao")
        self.assertEqual(normalizar_texto("A\u0301rvore"), "arvore")
        self.assertEqual(normalizar_texto("  Árvore  "), "  arvore  ")

    def test_prefixo_sem_acento_e_minusculo(self):
        self.trie.inserir("Árvore AVL", 1)
        self.trie.inserir("Álgebra Linear", 2)
        self.trie.inserir("ARQUIVO de Redes", 3)
        self.assertEqual(self.trie.buscar_prefixo("ar"), [1, 3])
        self.assertEqual(self.trie.buscar_prefixo("ÁRV"), [1])
        self.assertEqual(self.trie.buscar_prefixo("alge"), [2])
        self.assertEqual(self.trie.buscar_prefixo("mat"), [])

    def test_varias_tarefas_com_titulo_igual(self):
        for id_tarefa in (10, 2, 7):
            self.trie.inserir("Prova de Redes", id_tarefa)
        self.assertEqual(len(self.trie), 3)
        self.assertEqual(self.trie.buscar_prefixo("prova"), [2, 7, 10])
        self.assertEqual(self.trie.buscar_titulo("PROVA DE REDES"), [2, 7, 10])
        self.trie.remover("prova de redes", 7)
        self.assertEqual(self.trie.buscar_prefixo("prova"), [2, 10])
        self.assertEqual(len(self.trie), 2)

    def test_titulos_equivalentes_apos_normalizar(self):
        self.trie.inserir("Revisão", 11)
        self.trie.inserir("REVISAO", 12)
        self.trie.inserir("revisa\u0303o", 13)
        self.assertEqual(self.trie.buscar_titulo("revisão"), [11, 12, 13])
        self.trie.remover("REVISAO", 11)
        self.assertEqual(self.trie.buscar_titulo("revisão"), [12, 13])

    def test_exclusao_preserva_titulo_mais_longo(self):
        self.trie.inserir("Prova", 1)
        self.trie.inserir("Prova de Redes", 2)
        self.trie.inserir("Prova de Cálculo", 3)
        self.trie.remover("prova", 1)
        self.assertEqual(self.trie.buscar_titulo("prova"), [])
        self.assertEqual(self.trie.buscar_prefixo("prova"), [2, 3])
        self.trie.remover("prova de calculo", 3)
        self.assertEqual(self.trie.buscar_prefixo("prova"), [2])

    def test_exclusao_preserva_titulo_mais_curto(self):
        self.trie.inserir("Prova", 1)
        self.trie.inserir("Prova Final", 2)
        self.trie.remover("Prova Final", 2)
        self.assertEqual(self.trie.buscar_prefixo("prova"), [1])
        self.assertEqual(self.trie.buscar_titulo("prova"), [1])
        self.assertEqual(self.trie.buscar_prefixo("prova f"), [])

    def test_poda_apenas_de_ramos_vazios(self):
        self.trie.inserir("Casa", 1)
        self.trie.inserir("Caso", 2)
        self.trie.remover("Casa", 1)
        self.assertIsNone(self.trie._localizar("casa"))
        self.assertIsNotNone(self.trie._localizar("caso"))
        self.assertEqual(self.trie.buscar_prefixo("cas"), [2])
        self.trie.remover("Caso", 2)
        self.assertEqual(len(self.trie._raiz.filhos), 0)
        self.assertEqual(len(self.trie), 0)

    def test_edicao_de_titulo(self):
        self.trie.inserir("Trabalho de Português", 1)
        self.trie.inserir("Trabalho de Português", 2)
        self.trie.remover("TRABALHO DE PORTUGUES", 1)
        self.trie.inserir("Seminário de História", 1)
        self.assertEqual(self.trie.buscar_prefixo("trabalho"), [2])
        self.assertEqual(self.trie.buscar_prefixo("seminario"), [1])
        self.assertEqual(len(self.trie), 2)

    def test_prefixo_vazio_e_arvore_vazia(self):
        self.assertEqual(self.trie.buscar_prefixo(""), [])
        self.trie.inserir("Prova", 9)
        self.trie.inserir("Atividade", 1)
        self.assertEqual(self.trie.buscar_prefixo(""), [1, 9])
        self.assertEqual(self.trie.buscar_titulo("pro"), [])

    def test_erros_nao_alteram_o_indice(self):
        self.trie.inserir("Cálculo", 1)
        with self.assertRaises(ValueError):
            self.trie.inserir("CALCULO", 1)
        with self.assertRaises(KeyError):
            self.trie.remover("Cálculo", 2)
        with self.assertRaises(KeyError):
            self.trie.remover("Cal", 1)
        with self.assertRaises(KeyError):
            self.trie.remover("Rede", 1)
        with self.assertRaises(ValueError):
            self.trie.inserir("   ", 2)
        with self.assertRaises(TypeError):
            self.trie.inserir("Prova", True)
        with self.assertRaises(TypeError):
            self.trie.buscar_prefixo(22)
        self.assertEqual(self.trie.buscar_prefixo(""), [1])
        self.assertEqual(len(self.trie), 1)

    def test_lista_com_muitos_ids(self):
        for id_tarefa in range(100, 0, -1):
            self.trie.inserir("Prova", id_tarefa)
        no = self.trie._localizar("prova")
        self.assertIsInstance(no.ids, list)
        self.assertEqual(len(no.ids), 100)
        self.assertEqual(self.trie.buscar_prefixo("pro"), list(range(1, 101)))
        for id_tarefa in range(2, 101, 2):
            self.trie.remover("Prova", id_tarefa)
        self.assertEqual(self.trie.buscar_titulo("prova"), list(range(1, 101, 2)))

    def test_lista_com_muitos_filhos(self):
        # Várias primeiras letras, inclusive caracteres não ASCII.
        titulos = ["A", "B", "C", "D", "E", "F", "G", "Ω", "日", "Ж"]
        for i, titulo in enumerate(titulos):
            self.trie.inserir(titulo, i)
        self.assertIsInstance(self.trie._raiz.filhos, list)
        self.assertEqual(len(self.trie._raiz.filhos), len(titulos))
        for i, titulo in enumerate(titulos):
            self.assertEqual(self.trie.buscar_prefixo(titulo), [i])

    def test_remocao_de_filhos_no_inicio_meio_e_fim(self):
        for i, titulo in enumerate(("Casa", "Caso", "Castelo", "Casulo"), 1):
            self.trie.inserir(titulo, i)
        pai = self.trie._localizar("cas")
        self.assertEqual([f.caractere for f in pai.filhos], ["a", "o", "t", "u"])

        self.trie.remover("Casa", 1)
        self.trie.remover("Castelo", 3)
        self.trie.remover("Casulo", 4)
        self.assertEqual([f.caractere for f in pai.filhos], ["o"])
        self.assertEqual(self.trie.buscar_prefixo("cas"), [2])

    def test_resultados_sao_copias_independentes(self):
        self.trie.inserir("Prova", 3)
        self.trie.inserir("Prova", 1)
        self.trie.buscar_titulo("prova").clear()
        self.trie.buscar_prefixo("pro").append(99)
        self.assertEqual(self.trie.buscar_titulo("prova"), [1, 3])

    def test_titulo_longo_sem_recursao(self):
        titulo = "A" * 1600
        self.trie.inserir(titulo, 1)
        self.assertEqual(self.trie.buscar_prefixo("a" * 1500), [1])
        self.trie.remover(titulo, 1)
        self.assertEqual(len(self.trie._raiz.filhos), 0)

    def test_operacoes_mistas_com_resultado_de_referencia(self):
        rng = random.Random(42)
        titulos = ("Álgebra", "Árvore AVL", "Prova", "Prova Final", "Seminário", "Relatório")
        registros = []
        for id_tarefa in range(450):
            if registros and rng.random() < 0.4:
                titulo, ident = rng.choice(registros)
                self.trie.remover(titulo, ident)
                registros.remove((titulo, ident))
            else:
                titulo = rng.choice(titulos)
                self.trie.inserir(titulo, id_tarefa)
                registros.append((titulo, id_tarefa))

            prefixo = rng.choice(("", "a", "ÁRV", "PRO", "seminario", "RELAT", "z"))
            resultado = sorted(
                ident
                for titulo, ident in registros
                if normalizar_texto(titulo).startswith(normalizar_texto(prefixo))
            )
            self.assertEqual(self.trie.buscar_prefixo(prefixo), resultado)
            self.assertEqual(len(self.trie), len(registros))

    def test_integracao_com_estruturas_anteriores(self):
        # Simula cadastro, edição de título e exclusão pelo futuro gerenciador.
        tarefas = TabelaHash()
        heap = HeapIndexada(lambda ident: tarefas.buscar(ident)[1:])
        avl = ArvoreAVL()
        prazo = date(2026, 12, 20)
        for ident in (1, 2):
            tarefas.inserir(ident, ("Prova de Cálculo", 2, prazo))
            heap.inserir(ident)
            avl.inserir(prazo, ident)
            self.trie.inserir(tarefas.buscar(ident)[0], ident)

        self.trie.remover(tarefas.buscar(1)[0], 1)
        tarefas.inserir(1, ("Seminário", 2, prazo))
        self.trie.inserir(tarefas.buscar(1)[0], 1)
        self.assertEqual(self.trie.buscar_prefixo("semi"), [1])
        self.assertEqual(self.trie.buscar_prefixo("prova de cal"), [2])
        self.assertEqual(heap.consultar_minimo(), 1)
        self.assertEqual(avl.buscar_intervalo(prazo, prazo), [1, 2])

        self.trie.remover(tarefas.buscar(2)[0], 2)
        avl.remover(prazo, 2)
        heap.remover(2)
        tarefas.remover(2)
        self.assertEqual(self.trie.buscar_prefixo("prova"), [])
        self.assertEqual(self.trie.buscar_prefixo(""), [1])
        self.assertEqual(avl.buscar_intervalo(prazo, prazo), [1])
        self.assertFalse(tarefas.contem(2))
        self.assertFalse(heap.contem(2))


if __name__ == "__main__":
    unittest.main()
