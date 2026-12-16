import random
import unittest
from datetime import date
from unittest.mock import patch

from estruturas.avl import ArvoreAVL
from estruturas.grafo import GrafoDirecionado
from estruturas.heap import HeapIndexada
from estruturas.kmp import KMP, buscar_tarefas, construir_lps
from estruturas.normalizacao import normalizar_texto
from estruturas.tabela_hash import TabelaHash
from estruturas.trie import Trie


class TestKMP(unittest.TestCase):
    def test_tabela_lps_exemplos(self):
        casos = (
            ("", []),
            ("A", [0]),
            ("ABABC", [0, 0, 1, 2, 0]),
            ("AAAAA", [0, 1, 2, 3, 4]),
            ("AAACAAAAAC", [0, 1, 2, 0, 1, 2, 3, 3, 3, 4]),
            ("ABABACA", [0, 0, 1, 2, 3, 0, 1]),
            ("ABCDE", [0, 0, 0, 0, 0]),
        )
        for padrao, esperado in casos:
            with self.subTest(padrao=padrao):
                self.assertEqual(construir_lps(padrao), esperado)

    def test_reaproveitamento_de_prefixos(self):
        busca = KMP("ABABC")
        self.assertTrue(busca.contem("ABABABC"))
        self.assertTrue(busca.contem("xyzABABABCxyz"))
        self.assertFalse(busca.contem("ABABABAB"))
        self.assertEqual(busca.lps, (0, 0, 1, 2, 0))

    def test_padroes_com_caracteres_repetidos(self):
        busca = KMP("AAAAB")
        self.assertTrue(busca.contem("AAAAAAAAAB"))
        self.assertFalse(busca.contem("AAAAAAAAAA"))
        self.assertTrue(KMP("AAAA").contem("AAAAA"))
        self.assertTrue(KMP("ABABA").contem("ABABABA"))
        self.assertFalse(KMP("ABABA").contem("ABABBABA"))

    def test_termos_inexistentes_ou_maiores_que_texto(self):
        self.assertFalse(KMP("calculo").contem("Prova de Redes"))
        self.assertFalse(KMP("algoritmos").contem("algo"))
        self.assertFalse(KMP("a").contem(""))
        self.assertFalse(KMP("abc").contem("ab"))

    def test_inicio_meio_fim_e_texto_identico(self):
        busca = KMP("redes")
        for texto in ("Redes de computadores", "prova de REDES amanhã", "prova de redes", "REDES"):
            with self.subTest(texto=texto):
                self.assertTrue(busca.contem(texto))

    def test_normalizacao_unicode_e_caixa(self):
        busca = KMP("REVISAO DE CALCULO")
        self.assertTrue(busca.contem("Revisão de Cálculo - aula"))
        self.assertTrue(KMP("ação").contem("ACAO"))
        self.assertTrue(KMP("arvore").contem("A\u0301rvore AVL"))
        self.assertTrue(KMP("cál").contem("CALCULO"))
        self.assertEqual(busca.padrao, normalizar_texto("REVISAO DE CALCULO"))

    def test_vazios(self):
        for termo in ("", "   ", "\t\n", "\u0301"):
            busca = KMP(termo)
            self.assertEqual(busca.lps, ())
            self.assertTrue(busca.contem(""))
            self.assertTrue(busca.contem("Prova"))

        registros = [(2, "Prova", ""), (1, "Seminário", "Descrição")]
        self.assertEqual(buscar_tarefas("", registros), [1, 2])
        self.assertEqual(buscar_tarefas("  ", registros), [1, 2])
        self.assertEqual(buscar_tarefas("prova", []), [])
        self.assertEqual(buscar_tarefas("", []), [])

    def test_titulo_ou_descricao_sem_duplicatas(self):
        registros = [
            (3, "Prova", "Revisão de cálculo"),
            (2, "Cálculo II", "Questões de cálculo"),
            (1, "Trabalho de Cálculo", ""),
            (4, "Redes", "Protocolo IP"),
            (2, "Cálculo II", "Descrição repetida"),
        ]
        self.assertEqual(buscar_tarefas("CALCULO", registros), [1, 2, 3])
        self.assertEqual(buscar_tarefas("protocolo", registros), [4])
        self.assertEqual(buscar_tarefas("inexistente", registros), [])

    def test_nao_cruza_fronteira_entre_campos(self):
        registros = [(1, "AB", "CD"), (2, "ABCD", ""), (3, "", "ABCD")]
        self.assertEqual(buscar_tarefas("ABC", registros), [2, 3])
        self.assertEqual(buscar_tarefas("AB CD", registros), [])

    def test_lps_construida_uma_vez_por_pesquisa(self):
        registros = [
            (1, "Prova", "Revisão"),
            (2, "Revisão", "Revisão"),
            (3, "Trabalho", "Seminário"),
        ]
        with patch("estruturas.kmp.construir_lps", wraps=construir_lps) as construir:
            self.assertEqual(buscar_tarefas("REVISAO", iter(registros)), [1, 2])
            construir.assert_called_once_with("revisao")
            construir.reset_mock()
            self.assertEqual(buscar_tarefas("prova", registros), [1])
            construir.assert_called_once_with("prova")

    def test_reutilizacao_do_mesmo_pesquisador(self):
        with patch("estruturas.kmp.construir_lps", wraps=construir_lps) as construir:
            busca = KMP("ABA")
            self.assertTrue(busca.contem("ABA"))
            self.assertFalse(busca.contem("ABB"))
            self.assertTrue(busca.contem("XXABA"))
            construir.assert_called_once_with("aba")

    def test_tipos_invalidos(self):
        with self.assertRaises(TypeError):
            construir_lps(12)
        with self.assertRaises(TypeError):
            KMP(None)
        with self.assertRaises(TypeError):
            KMP("a").contem(None)
        with self.assertRaises(TypeError):
            KMP("").contem(None)

    def test_texto_longo_com_repeticoes(self):
        texto = "a" * 50000 + "b"
        self.assertTrue(KMP("a" * 1000 + "b").contem(texto))
        self.assertFalse(KMP("a" * 1000 + "c").contem(texto))

    def test_buscas_mistas_contra_referencia_ingenua(self):
        rng = random.Random(42)
        # A referência usa somente comparação direta de fatias;
        # nenhum método pronto de busca é usado para testar as respostas.
        for _ in range(1000):
            texto = "".join(rng.choice("aab") for _ in range(rng.randrange(60)))
            padrao = "".join(rng.choice("aab") for _ in range(rng.randrange(12)))
            esperado = any(
                texto[i:i + len(padrao)] == padrao
                for i in range(len(texto) - len(padrao) + 1)
            )
            self.assertEqual(KMP(padrao).contem(texto), esperado, (texto, padrao))

    def test_lps_contra_prefixo_sufixo_por_forca_bruta(self):
        rng = random.Random(23)
        for _ in range(200):
            padrao = "".join(rng.choice("aab") for _ in range(rng.randrange(40)))
            esperada = []
            for i in range(len(padrao)):
                trecho = padrao[:i + 1]
                maior = 0
                for tamanho in range(1, len(trecho)):
                    if trecho[:tamanho] == trecho[-tamanho:]:
                        maior = tamanho
                esperada.append(maior)
            self.assertEqual(construir_lps(padrao), esperada)

    def test_integracao_com_todas_as_estruturas_anteriores(self):
        # Dados provisórios: título, descrição, prioridade, prazo, status.
        tarefas = TabelaHash()
        heap = HeapIndexada(lambda ident: tarefas.buscar(ident)[2:4])
        avl = ArvoreAVL()
        trie = Trie()
        grafo = GrafoDirecionado(lambda ident: tarefas.buscar(ident)[4])
        prazo = date(2026, 12, 20)

        def pesquisar(termo):
            return buscar_tarefas(
                termo,
                ((ident, dados[0], dados[1]) for ident, dados in tarefas.itens()),
            )

        for ident, titulo, descricao in (
            (1, "Cálculo", "Resolver exercícios"),
            (2, "Prova", "Cálculo e álgebra"),
            (3, "Relatório de Cálculo", "Cálculo"),
        ):
            tarefas.inserir(ident, (titulo, descricao, 2, prazo, False))
            heap.inserir(ident)
            avl.inserir(prazo, ident)
            trie.inserir(titulo, ident)
            grafo.adicionar_vertice(ident)

        grafo.adicionar_dependencia(1, 2)
        self.assertEqual(pesquisar("calculo"), [1, 2, 3])
        self.assertEqual(trie.buscar_prefixo("calculo"), [1])

        dados = tarefas.buscar(2)
        tarefas.inserir(2, (dados[0], "Revisão de Física", *dados[2:]))
        self.assertEqual(pesquisar("calculo"), [1, 3])
        self.assertEqual(pesquisar("fisica"), [2])

        grafo.remover_vertice(3)
        heap.remover(3)
        avl.remover(prazo, 3)
        trie.remover(tarefas.buscar(3)[0], 3)
        tarefas.remover(3)
        self.assertEqual(pesquisar("calculo"), [1])
        self.assertEqual(pesquisar(""), [1, 2])
        self.assertEqual(trie.buscar_prefixo(""), [1, 2])
        self.assertEqual(avl.buscar_intervalo(prazo, prazo), [1, 2])
        self.assertEqual(grafo.arestas(), [(1, 2)])
        self.assertEqual(len(heap), 2)


if __name__ == "__main__":
    unittest.main()
