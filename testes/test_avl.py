import math
import random
import unittest
from datetime import date, timedelta

from estruturas.avl import ArvoreAVL
from estruturas.heap import HeapIndexada
from estruturas.tabela_hash import TabelaHash


class TestArvoreAVL(unittest.TestCase):
    def setUp(self):
        self.arvore = ArvoreAVL()
        self.base = date(2026, 12, 18)

    def verificar_invariantes(self, esperadas):
        """Valida ordenação estrita, alturas, equilíbrio e número de nós."""
        def verificar(no, inferior=None, superior=None):
            if no is None:
                return 0, 0
            if inferior is not None:
                self.assertLess(inferior, no.chave)
            if superior is not None:
                self.assertLess(no.chave, superior)

            alt_e, qtd_e = verificar(no.esquerda, inferior, no.chave)
            alt_d, qtd_d = verificar(no.direita, no.chave, superior)
            self.assertLessEqual(abs(alt_e - alt_d), 1)
            self.assertEqual(no.altura, 1 + max(alt_e, alt_d))
            return no.altura, 1 + qtd_e + qtd_d

        altura, quantidade = verificar(self.arvore._raiz)
        self.assertEqual(altura, self.arvore.altura)
        self.assertEqual(quantidade, len(self.arvore))
        self.assertEqual(self.arvore.em_ordem(), sorted(esperadas))

    def _testar_rotacao(self, ids):
        esperadas = []
        for id_tarefa in ids:
            self.arvore.inserir(self.base, id_tarefa)
            esperadas.append((self.base, id_tarefa))
            self.verificar_invariantes(esperadas)
        self.assertEqual(self.arvore._raiz.chave, (self.base, 20))

    def test_rotacao_ll(self):
        self._testar_rotacao((30, 20, 10))

    def test_rotacao_rr(self):
        self._testar_rotacao((10, 20, 30))

    def test_rotacao_lr(self):
        self._testar_rotacao((30, 10, 20))

    def test_rotacao_rl(self):
        self._testar_rotacao((10, 30, 20))

    def test_prazos_iguais(self):
        esperadas = []
        for id_tarefa in range(100, 0, -1):
            self.arvore.inserir(self.base, id_tarefa)
            esperadas.append((self.base, id_tarefa))
        self.verificar_invariantes(esperadas)
        self.assertEqual(
            self.arvore.buscar_intervalo(self.base, self.base), list(range(1, 101))
        )
        self.arvore.remover(self.base, 41)
        esperadas.remove((self.base, 41))
        self.verificar_invariantes(esperadas)
        self.assertTrue(self.arvore.contem(self.base, 40))
        self.assertFalse(self.arvore.contem(self.base, 41))
        self.assertTrue(self.arvore.contem(self.base, 42))

    def test_intervalo_inclusivo_e_ordenado(self):
        chaves = [
            (self.base + timedelta(days=2), 1),
            (self.base, 2),
            (self.base + timedelta(days=2), 3),
            (self.base + timedelta(days=4), 4),
            (self.base, 5),
            (self.base + timedelta(days=1), 6),
        ]
        for prazo, id_tarefa in chaves:
            self.arvore.inserir(prazo, id_tarefa)
        self.verificar_invariantes(chaves)
        self.assertEqual(
            self.arvore.buscar_intervalo(self.base, self.base + timedelta(days=2)),
            [2, 5, 6, 1, 3],
        )
        self.assertEqual(
            self.arvore.buscar_intervalo(self.base + timedelta(days=3), self.base + timedelta(days=4)),
            [4],
        )
        self.assertEqual(
            self.arvore.buscar_intervalo(self.base - timedelta(days=5), self.base - timedelta(days=1)),
            [],
        )
        self.assertEqual(self.arvore.buscar_intervalo(date.min, date.max), [2, 5, 6, 1, 3, 4])

    def test_intervalo_entre_anos(self):
        chaves = [(date(2027, 1, 1), 1), (date(2026, 12, 31), 2), (date(2027, 1, 1), 3)]
        for prazo, id_tarefa in chaves:
            self.arvore.inserir(prazo, id_tarefa)
        self.verificar_invariantes(chaves)
        self.assertEqual(self.arvore.buscar_intervalo(date(2026, 12, 31), date(2027, 1, 1)), [2, 1, 3])

    def test_remocao_folha_um_filho_dois_filhos_e_raiz(self):
        ids = (40, 20, 60, 10, 30, 50, 70, 55)
        esperadas = [(self.base, i) for i in ids]
        for chave in esperadas:
            self.arvore.inserir(*chave)

        # 10: folha; 50: um filho; 60: dois filhos; depois a raiz.
        for id_tarefa in (10, 50, 60):
            chave = self.base, id_tarefa
            self.arvore.remover(*chave)
            esperadas.remove(chave)
            self.verificar_invariantes(esperadas)
        while esperadas:
            chave = self.arvore._raiz.chave
            self.arvore.remover(*chave)
            esperadas.remove(chave)
            self.verificar_invariantes(esperadas)

    def test_rotacoes_apos_remocao(self):
        # Cada caso provoca uma das quatro situações de desbalanceamento.
        casos = [
            ((30, 20, 40, 10), 40, 20),  # LL
            ((30, 20, 40, 50), 20, 40),  # RR
            ((30, 10, 40, 20), 40, 20),  # LR
            ((30, 20, 50, 40), 20, 40),  # RL
            ((30, 20, 40, 10, 25), 40, 20),  # filho com FB = 0
            ((30, 20, 40, 35, 50), 20, 40),
        ]
        for ids, removido, nova_raiz in casos:
            with self.subTest(ids=ids, removido=removido):
                self.arvore = ArvoreAVL()
                esperadas = [(self.base, i) for i in ids]
                for chave in esperadas:
                    self.arvore.inserir(*chave)
                self.arvore.remover(self.base, removido)
                esperadas.remove((self.base, removido))
                self.verificar_invariantes(esperadas)
                self.assertEqual(self.arvore._raiz.chave, (self.base, nova_raiz))

    def test_insercoes_ordenadas_e_exclusoes_sucessivas(self):
        esperadas = [(self.base, i) for i in range(500)]
        for chave in esperadas:
            self.arvore.inserir(*chave)
        self.verificar_invariantes(esperadas)
        self.assertLessEqual(self.arvore.altura, math.ceil(1.45 * math.log2(502)))
        for id_tarefa in range(0, 500, 2):
            chave = self.base, id_tarefa
            self.arvore.remover(*chave)
            esperadas.remove(chave)
            self.verificar_invariantes(esperadas)

    def test_operacoes_mistas_e_intervalos(self):
        gerador = random.Random(42)
        esperadas = []
        for i in range(600):
            if esperadas and gerador.random() < 0.4:
                chave = gerador.choice(esperadas)
                self.arvore.remover(*chave)
                esperadas.remove(chave)
            else:
                chave = (self.base + timedelta(days=gerador.randrange(60)), i)
                self.arvore.inserir(*chave)
                esperadas.append(chave)

            inicio = self.base + timedelta(days=gerador.randrange(60))
            fim = inicio + timedelta(days=gerador.randrange(15))
            resultado = [ident for prazo, ident in sorted(esperadas) if inicio <= prazo <= fim]
            self.assertEqual(self.arvore.buscar_intervalo(inicio, fim), resultado)
            self.verificar_invariantes(esperadas)

    def test_erros_e_arvore_vazia(self):
        self.assertEqual(self.arvore.buscar_intervalo(self.base, self.base), [])
        self.assertFalse(self.arvore.contem(self.base, 1))
        with self.assertRaises(KeyError):
            self.arvore.remover(self.base, 1)
        with self.assertRaises(ValueError):
            self.arvore.buscar_intervalo(self.base, self.base - timedelta(days=1))
        with self.assertRaises(TypeError):
            self.arvore.inserir("18/12/2026", 1)
        with self.assertRaises(TypeError):
            self.arvore.inserir(self.base, True)

        self.arvore.inserir(self.base, 1)
        with self.assertRaises(ValueError):
            self.arvore.inserir(self.base, 1)
        with self.assertRaises(KeyError):
            self.arvore.remover(self.base, 2)
        self.verificar_invariantes([(self.base, 1)])

    def test_integracao_alteracao_de_prazo_com_hash_e_heap(self):
        # Ainda não há gerenciador central: reproduz a sequência planejada.
        tarefas = TabelaHash()
        heap = HeapIndexada(tarefas.buscar)
        outra_data = self.base + timedelta(days=2)
        for id_tarefa, prazo in ((1, self.base), (2, outra_data)):
            tarefas.inserir(id_tarefa, (2, prazo))
            self.arvore.inserir(prazo, id_tarefa)
            heap.inserir(id_tarefa)

        nova_data = self.base - timedelta(days=1)
        self.arvore.remover(outra_data, 2)
        tarefas.inserir(2, (2, nova_data))
        self.arvore.inserir(nova_data, 2)
        heap.atualizar(2)
        self.verificar_invariantes([(self.base, 1), (nova_data, 2)])
        self.assertFalse(self.arvore.contem(outra_data, 2))
        self.assertEqual(self.arvore.buscar_intervalo(nova_data, self.base), [2, 1])
        self.assertEqual(heap.consultar_minimo(), 2)

        self.arvore.remover(nova_data, 2)
        heap.remover(2)
        tarefas.remover(2)
        self.verificar_invariantes([(self.base, 1)])
        self.assertFalse(heap.contem(2))
        self.assertFalse(tarefas.contem(2))


if __name__ == "__main__":
    unittest.main()
