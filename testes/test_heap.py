import random
import unittest
from dataclasses import dataclass
from datetime import date, timedelta

from estruturas.heap import HeapIndexada
from estruturas.tabela_hash import TabelaHash


@dataclass
class DadosTarefa:
    """Registro provisório: o modelo completo virá em outra etapa."""

    prioridade: int
    prazo: date


class TestHeapIndexada(unittest.TestCase):
    def setUp(self):
        self.tarefas = TabelaHash[DadosTarefa]()
        self.heap = HeapIndexada(self.obter_chave)
        self.prazo = date(2026, 12, 20)

    def obter_chave(self, id_tarefa):
        tarefa = self.tarefas.buscar(id_tarefa)
        return tarefa.prioridade, tarefa.prazo

    def inserir(self, id_tarefa, prioridade=2, prazo=None):
        self.tarefas.inserir(id_tarefa, DadosTarefa(prioridade, prazo or self.prazo))
        self.heap.inserir(id_tarefa)

    def verificar_invariantes(self):
        ids = self.heap.ids()
        self.assertEqual(len(ids), len(self.heap))
        self.assertEqual(len(ids), len(self.heap._posicoes))
        self.assertEqual(len(set(ids)), len(ids))
        for i, id_tarefa in enumerate(ids):
            self.assertEqual(self.heap._posicoes.buscar(id_tarefa), i)
            self.assertTrue(self.heap.contem(id_tarefa))
            if i > 0:
                pai = ids[(i - 1) // 2]
                self.assertLessEqual(
                    (*self.obter_chave(pai), pai),
                    (*self.obter_chave(id_tarefa), id_tarefa),
                )

    def test_insercao_e_desempates(self):
        self.inserir(8, 1, self.prazo)
        self.inserir(5, 1, self.prazo)
        self.inserir(9, 1, self.prazo - timedelta(days=1))
        self.inserir(1, 2, self.prazo - timedelta(days=5))
        self.verificar_invariantes()
        self.assertEqual([self.heap.extrair_minimo() for _ in range(4)], [9, 5, 8, 1])
        self.verificar_invariantes()

    def test_atualizacao_prioridade_sobe_e_desce(self):
        for id_tarefa in (10, 20, 30, 40, 50, 60, 70):
            self.inserir(id_tarefa, 2)
        self.tarefas.buscar(70).prioridade = 1
        self.heap.atualizar(70)
        self.assertEqual(self.heap.consultar_minimo(), 70)
        self.verificar_invariantes()
        self.tarefas.buscar(70).prioridade = 3
        self.heap.atualizar(70)
        self.assertEqual(self.heap.consultar_minimo(), 10)
        self.verificar_invariantes()

    def test_edicao_prazo_sem_alterar_prioridade(self):
        self.inserir(1)
        self.inserir(2)
        self.tarefas.buscar(2).prazo -= timedelta(days=1)
        self.heap.atualizar(2)
        self.assertEqual(self.heap.consultar_minimo(), 2)
        self.verificar_invariantes()
        self.tarefas.buscar(2).prazo += timedelta(days=3)
        self.heap.atualizar(2)
        self.assertEqual(self.heap.consultar_minimo(), 1)
        self.verificar_invariantes()

    def test_remocao_intermediaria_com_sift_down(self):
        for id_tarefa in (10, 20, 30, 40, 50, 60, 70):
            self.inserir(id_tarefa)
        self.assertEqual(self.heap.remover(20), 20)
        self.assertFalse(self.heap.contem(20))
        self.assertEqual(self.heap.ids(), (10, 40, 30, 70, 50, 60))
        self.verificar_invariantes()

    def test_remocao_intermediaria_com_sift_up(self):
        # O último ID, 40, é menor que o pai (50) da posição de 60.
        for id_tarefa in (1, 50, 20, 60, 70, 30, 40):
            self.inserir(id_tarefa)
        self.assertEqual(self.heap.remover(60), 60)
        self.assertFalse(self.heap.contem(60))
        self.assertEqual(self.heap.ids(), (1, 40, 20, 50, 70, 30))
        self.verificar_invariantes()

    def test_remocao_ultimo_raiz_e_unico(self):
        for id_tarefa in (1, 2, 3):
            self.inserir(id_tarefa)
        self.assertEqual(self.heap.remover(3), 3)
        self.verificar_invariantes()
        self.assertEqual(self.heap.extrair_minimo(), 1)
        self.verificar_invariantes()
        self.assertEqual(self.heap.remover(2), 2)
        self.verificar_invariantes()
        self.assertEqual(len(self.heap), 0)

    def test_erros_nao_alteram_a_heap(self):
        with self.assertRaises(IndexError):
            self.heap.consultar_minimo()
        with self.assertRaises(IndexError):
            self.heap.extrair_minimo()
        with self.assertRaises(KeyError):
            self.heap.inserir(1)
        self.inserir(2)
        with self.assertRaises(ValueError):
            self.heap.inserir(2)
        with self.assertRaises(KeyError):
            self.heap.remover(3)
        with self.assertRaises(KeyError):
            self.heap.atualizar(3)
        self.assertEqual(self.heap.ids(), (2,))
        self.verificar_invariantes()

    def test_rehashing_da_hash_auxiliar(self):
        for i in range(400):
            self.inserir(i * 16, i % 3 + 1)
        self.assertGreater(self.heap._posicoes.capacidade, 16)
        self.assertGreater(self.tarefas.capacidade, 16)
        self.verificar_invariantes()
        for i in range(0, 400, 2):
            self.heap.remover(i * 16)
            self.tarefas.remover(i * 16)
        self.verificar_invariantes()
        esperados = sorted(
            (id_tarefa for id_tarefa, _ in self.tarefas.itens()),
            key=lambda id_tarefa: (*self.obter_chave(id_tarefa), id_tarefa),
        )
        self.assertEqual(
            [self.heap.extrair_minimo() for _ in range(len(esperados))], esperados
        )
        self.verificar_invariantes()

    def test_operacoes_mistas_com_referencia_ordenada(self):
        gerador = random.Random(42)
        disponiveis = []
        proximo_id = 1
        for _ in range(600):
            operacao = gerador.randrange(4) if disponiveis else 0
            if operacao == 0:
                self.inserir(proximo_id, gerador.randint(1, 3))
                disponiveis.append(proximo_id)
                proximo_id += 1
            elif operacao == 1:
                id_tarefa = gerador.choice(disponiveis)
                self.tarefas.buscar(id_tarefa).prioridade = gerador.randint(1, 3)
                self.heap.atualizar(id_tarefa)
            elif operacao == 2:
                id_tarefa = gerador.choice(disponiveis)
                self.heap.remover(id_tarefa)
                self.tarefas.remover(id_tarefa)
                disponiveis.remove(id_tarefa)
            else:
                esperado = min(
                    disponiveis,
                    key=lambda id_tarefa: (*self.obter_chave(id_tarefa), id_tarefa),
                )
                self.assertEqual(self.heap.extrair_minimo(), esperado)
                self.tarefas.remover(esperado)
                disponiveis.remove(esperado)

            self.verificar_invariantes()
            self.assertEqual(sorted(self.heap.ids()), sorted(disponiveis))
            if disponiveis:
                self.assertEqual(
                    self.heap.consultar_minimo(),
                    min(disponiveis, key=lambda id_tarefa: (*self.obter_chave(id_tarefa), id_tarefa)),
                )


if __name__ == "__main__":
    unittest.main()
