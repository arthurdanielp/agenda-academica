import unittest

from estruturas.tabela_hash import TabelaHash


class TestTabelaHash(unittest.TestCase):
    def test_insercao_e_busca(self):
        tabela = TabelaHash[str]()
        tabela.inserir(1, "Prova")
        tabela.inserir(2, "Trabalho")
        self.assertEqual(tabela.buscar(1), "Prova")
        self.assertEqual(tabela.buscar(2), "Trabalho")
        self.assertEqual(len(tabela), 2)

    def test_colisoes_por_encadeamento(self):
        tabela = TabelaHash[str](4)
        # 1, 5 e 9 possuem o mesmo resto quando divididos por 4.
        for chave in (1, 5, 9):
            tabela.inserir(chave, f"Tarefa {chave}")

        self.assertEqual(tabela.capacidade, 4)
        self.assertEqual(len(tabela), 3)
        for chave in (1, 5, 9):
            self.assertEqual(tabela.buscar(chave), f"Tarefa {chave}")

    def test_remocao_no_inicio_meio_e_fim_da_cadeia(self):
        # Inserção no início: cadeia 25 -> 17 -> 9 -> 1.
        chaves = (1, 9, 17, 25)
        for alvo in (25, 17, 1):
            with self.subTest(alvo=alvo):
                tabela = TabelaHash[int](8)
                for chave in chaves:
                    tabela.inserir(chave, chave * 10)

                self.assertEqual(tabela.remover(alvo), alvo * 10)
                self.assertFalse(tabela.contem(alvo))
                self.assertEqual(len(tabela), 3)
                for chave in chaves:
                    if chave != alvo:
                        self.assertEqual(tabela.buscar(chave), chave * 10)

    def test_atualizacao_de_chave_existente(self):
        tabela = TabelaHash[str](4)
        for chave in (1, 5, 9):
            tabela.inserir(chave, "Original")
        tabela.inserir(5, "Editada")
        self.assertEqual(tabela.buscar(5), "Editada")
        self.assertEqual(len(tabela), 3)
        self.assertEqual(tabela.capacidade, 4)

    def test_limite_do_fator_de_carga(self):
        tabela = TabelaHash[int]()
        for chave in range(12):
            tabela.inserir(chave, chave)
        self.assertEqual(tabela.capacidade, 16)
        self.assertEqual(tabela.fator_carga, 0.75)

        tabela.inserir(12, 12)
        self.assertEqual(tabela.capacidade, 32)
        self.assertEqual(len(tabela), 13)
        self.assertAlmostEqual(tabela.fator_carga, 13 / 32)

    def test_rehashing_redistribui_colisoes(self):
        tabela = TabelaHash[str](4)
        for chave in (1, 5, 9, 13):
            tabela.inserir(chave, f"Tarefa {chave}")
        self.assertEqual(tabela.capacidade, 8)
        for chave in (1, 5, 9, 13):
            self.assertEqual(tabela.buscar(chave), f"Tarefa {chave}")
        self.assertEqual(len(tabela), 4)
        self.assertEqual(
            sorted(tabela.itens()),
            [(chave, f"Tarefa {chave}") for chave in (1, 5, 9, 13)],
        )

    def test_varios_redimensionamentos(self):
        tabela = TabelaHash[int]()
        # IDs espaçados provocam muitas colisões durante o crescimento.
        for i in range(500):
            tabela.inserir(i * 16, i)

        self.assertEqual(tabela.capacidade, 1024)
        self.assertEqual(len(tabela), 500)
        for i in range(500):
            self.assertEqual(tabela.buscar(i * 16), i)

        for i in range(0, 500, 2):
            self.assertEqual(tabela.remover(i * 16), i)
        self.assertEqual(len(tabela), 250)
        for i in range(500):
            if i % 2 == 0:
                self.assertFalse(tabela.contem(i * 16))
            else:
                self.assertEqual(tabela.buscar(i * 16), i)

    def test_instancias_independentes_e_indice_zero(self):
        principal = TabelaHash[str]()
        indice_heap = TabelaHash[int]()
        principal.inserir(10, "Prova de ED II")
        indice_heap.inserir(10, 0)
        self.assertTrue(indice_heap.contem(10))
        self.assertEqual(indice_heap.buscar(10), 0)

        indice_heap.inserir(10, 4)
        self.assertEqual(indice_heap.buscar(10), 4)
        self.assertEqual(principal.buscar(10), "Prova de ED II")
        indice_heap.remover(10)
        self.assertTrue(principal.contem(10))

    def test_chaves_ausentes_e_valor_none(self):
        tabela = TabelaHash()
        self.assertFalse(tabela.contem(42))
        with self.assertRaises(KeyError):
            tabela.buscar(42)
        with self.assertRaises(KeyError):
            tabela.remover(42)

        tabela.inserir(42, None)
        self.assertTrue(tabela.contem(42))
        self.assertIsNone(tabela.buscar(42))
        self.assertIsNone(tabela.remover(42))
        self.assertFalse(tabela.contem(42))
        self.assertEqual(len(tabela), 0)

    def test_validacao_e_capacidade_minima(self):
        for invalida in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                TabelaHash(invalida)

        tabela = TabelaHash[int](1)
        with self.assertRaises(TypeError):
            tabela.inserir("1", 10)
        with self.assertRaises(TypeError):
            tabela.buscar(True)

        tabela.inserir(1, 99)
        self.assertEqual(tabela.capacidade, 2)
        self.assertEqual(tabela.buscar(1), 99)


if __name__ == "__main__":
    unittest.main()
