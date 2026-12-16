import json
import unittest
from dataclasses import FrozenInstanceError
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from modelos.tarefa import Status, Tarefa
from servicos.gerenciador import ErroRecuperacao, GerenciadorTarefas
from servicos.persistencia import ErroPersistencia, PersistenciaJSON


class TestGerenciador(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.caminho = Path(self.tmp.name) / "dados" / "tarefas.json"
        self.g = GerenciadorTarefas(self.caminho)
        self.base = date(2026, 12, 20)

    def criar(self, titulo="Prova de Cálculo", **kwargs):
        dados = {
            "titulo": titulo, "descricao": "Revisão de álgebra",
            "disciplina": "ED II", "tipo": "prova", "prazo": self.base,
        }
        dados.update(kwargs)
        return self.g.criar(**dados)

    @staticmethod
    def ids(tarefas):
        return [t.id for t in tarefas]

    def verificar_invariantes(self):
        estado = self.g._estado
        tarefas = [t for _, t in estado.tarefas.itens()]
        ids = sorted(t.id for t in tarefas)
        self.assertEqual(sorted(self.ids(self.g.listar())), ids)
        self.assertEqual(estado.avl.em_ordem(), sorted((t.prazo, t.id) for t in tarefas))
        self.assertEqual(estado.trie.buscar_prefixo(""), ids)
        self.assertEqual(estado.grafo.vertices(), ids)
        self.assertFalse(estado.grafo.tem_ciclo())
        ativos = sorted(t.id for t in tarefas if not t.concluida)
        self.assertEqual(sorted(estado.heap.ids()), ativos)
        self.assertEqual(len(estado.heap._posicoes), len(ativos))
        for i, ident in enumerate(estado.heap.ids()):
            self.assertEqual(estado.heap._posicoes.buscar(ident), i)
            if i:
                pai = estado.heap.ids()[(i - 1) // 2]
                self.assertLessEqual((*estado.chave_heap(pai), pai), (*estado.chave_heap(ident), ident))
        for a, b in estado.grafo.arestas():
            self.assertIn(a, estado.grafo.dependencias(b))
            self.assertIn(b, estado.grafo.dependentes(a))
            if estado.esta_concluida(b):
                self.assertTrue(estado.esta_concluida(a))
        for t in tarefas:
            self.assertIn(t.id, estado.trie.buscar_titulo(t.titulo))

    def retrato(self):
        return (
            self.g.listar(), self.g.arestas(), self.g._estado.proximo_id,
            self.ids(self.g.buscar_prefixo("")), self.ids(self.g.buscar_conteudo("")),
            sorted(self.ids(self.g.fila_prioridades())), self.g.mais_prioritaria(),
        )

    def test_primeiro_uso_sem_json_e_primeiro_cadastro(self):
        self.assertFalse(self.caminho.exists())
        self.assertEqual(self.g.listar(), [])
        self.assertEqual(self.g.buscar_prefixo(""), [])
        self.assertEqual(self.g.buscar_conteudo(""), [])
        self.assertIsNone(self.g.mais_prioritaria())
        tarefa = self.criar()
        self.assertEqual(tarefa.id, 1)
        self.assertTrue(self.caminho.exists())
        self.assertEqual(GerenciadorTarefas(self.caminho).buscar(1), tarefa)
        self.verificar_invariantes()

    def test_modelo_imutavel_e_validacoes(self):
        t = self.criar()
        with self.assertRaises(FrozenInstanceError):
            t.titulo = "Mudança externa"
        for campos in (
            {"titulo": ""},
            {"titulo": "\u0301"},
            {"disciplina": " "},
            {"tipo": ""},
            {"prioridade": 0},
            {"prioridade": True},
            {"status": "outro"},
            {"prazo": "20/12/2026"},
            {"descricao": None},
            {"id": 9},
        ):
            with self.subTest(campos=campos):
                with self.assertRaises((ValueError, TypeError)):
                    self.g.editar(t.id, **campos)
        self.assertEqual(self.g.buscar(t.id), t)
        self.verificar_invariantes()

    def test_crud_e_todas_as_consultas(self):
        a = self.criar("Prova de Cálculo", prioridade=3)
        b = self.criar("Prova de Cálculo", prazo=self.base - timedelta(days=1))
        c = self.criar("Trabalho de Redes", descricao="Cálculo de endereços", prioridade=1)
        self.assertEqual(self.ids(self.g.listar()), [b.id, a.id, c.id])
        self.assertEqual(self.ids(self.g.buscar_intervalo(self.base, self.base)), [a.id, c.id])
        self.assertEqual(self.ids(self.g.buscar_titulo("PROVA DE CALCULO")), [a.id, b.id])
        self.assertEqual(self.ids(self.g.buscar_prefixo("prova")), [a.id, b.id])
        self.assertEqual(self.ids(self.g.buscar_conteudo("calculo")), [a.id, b.id, c.id])
        self.assertEqual(self.g.mais_prioritaria(), c)
        novo = self.g.editar(a.id, titulo="Seminário", prazo=self.base - timedelta(days=2), prioridade=1, descricao="Pesquisa")
        self.assertEqual(self.g.mais_prioritaria(), novo)
        self.assertEqual(self.ids(self.g.buscar_prefixo("prova")), [b.id])
        self.assertEqual(self.ids(self.g.buscar_conteudo("calculo")), [b.id, c.id])
        self.assertEqual(self.ids(self.g.listar()), [a.id, b.id, c.id])
        self.g.excluir(b.id)
        with self.assertRaises(KeyError):
            self.g.buscar(b.id)
        self.assertEqual(self.g.buscar_prefixo("prova"), [])
        self.verificar_invariantes()

    def test_ids_nao_reutilizados_apos_excluir_e_reiniciar(self):
        a = self.criar()
        self.g.excluir(a.id)
        self.g = GerenciadorTarefas(self.caminho)
        self.assertEqual(self.criar().id, a.id + 1)
        self.verificar_invariantes()

    def test_edicao_de_descricao_so_muda_hash_sem_reconstruir(self):
        t = self.criar()
        estado = self.g._estado
        with (
            patch.object(estado.tarefas, "inserir", wraps=estado.tarefas.inserir) as hash_inserir,
            patch.object(estado.avl, "inserir") as avl_i,
            patch.object(estado.avl, "remover") as avl_r,
            patch.object(estado.heap, "atualizar") as heap_a,
            patch.object(estado.heap, "inserir") as heap_i,
            patch.object(estado.heap, "remover") as heap_r,
            patch.object(estado.trie, "inserir") as trie_i,
            patch.object(estado.trie, "remover") as trie_r,
            patch.object(estado.grafo, "adicionar_dependencia") as grafo_i,
            patch.object(estado.grafo, "remover_dependencia") as grafo_r,
        ):
            nova = self.g.editar(t.id, descricao="Nova descrição", disciplina="Redes", tipo="seminário")
            hash_inserir.assert_called_once_with(t.id, nova)
            for mock in (avl_i, avl_r, heap_a, heap_i, heap_r, trie_i, trie_r, grafo_i, grafo_r):
                mock.assert_not_called()
        self.assertIs(self.g._estado, estado)
        self.verificar_invariantes()

    def test_edicao_de_prazo_prioridade_e_titulo_atualiza_indices_uma_vez(self):
        t = self.criar()
        estado = self.g._estado
        prazo = self.base + timedelta(days=5)
        with (
            patch.object(estado.avl, "inserir", wraps=estado.avl.inserir) as avl_i,
            patch.object(estado.avl, "remover", wraps=estado.avl.remover) as avl_r,
            patch.object(estado.heap, "atualizar", wraps=estado.heap.atualizar) as heap_a,
            patch.object(estado.trie, "inserir", wraps=estado.trie.inserir) as trie_i,
            patch.object(estado.trie, "remover", wraps=estado.trie.remover) as trie_r,
            patch.object(estado.grafo, "adicionar_dependencia") as grafo_i,
        ):
            self.g.editar(t.id, titulo="Seminário", prazo=prazo, prioridade=1)
            avl_i.assert_called_once_with(prazo, t.id)
            avl_r.assert_called_once_with(t.prazo, t.id)
            heap_a.assert_called_once_with(t.id)
            trie_i.assert_called_once_with("Seminário", t.id)
            trie_r.assert_called_once_with(t.titulo, t.id)
            grafo_i.assert_not_called()
        self.assertIs(self.g._estado, estado)
        self.verificar_invariantes()

    def test_prioridade_isolada_atualiza_heap_e_hash(self):
        t = self.criar()
        e = self.g._estado
        with (
            patch.object(e.tarefas, "inserir", wraps=e.tarefas.inserir) as hash_i,
            patch.object(e.heap, "atualizar", wraps=e.heap.atualizar) as heap_a,
            patch.object(e.avl, "inserir") as avl_i,
            patch.object(e.avl, "remover") as avl_r,
            patch.object(e.trie, "inserir") as trie_i,
            patch.object(e.trie, "remover") as trie_r,
            patch.object(e.grafo, "adicionar_dependencia") as grafo_i,
            patch.object(e.grafo, "remover_dependencia") as grafo_r,
        ):
            nova = self.g.editar(t.id, prioridade=1)
            hash_i.assert_called_once_with(t.id, nova)
            heap_a.assert_called_once_with(t.id)
            for mock in (avl_i, avl_r, trie_i, trie_r, grafo_i, grafo_r):
                mock.assert_not_called()
        self.assertIs(self.g._estado, e)
        self.verificar_invariantes()

    def test_titulo_equivalente_nao_reindexado_e_consultas_nao_salvam(self):
        t = self.criar()
        estado = self.g._estado
        with (
            patch.object(estado.trie, "inserir") as inserir,
            patch.object(estado.trie, "remover") as remover,
        ):
            self.g.editar(t.id, titulo="PROVA DE CALCULO")
            inserir.assert_not_called()
            remover.assert_not_called()
        with patch.object(self.g._persistencia, "salvar") as salvar:
            self.assertEqual(self.g.editar(t.id), self.g.buscar(t.id))
            self.g.listar()
            self.g.buscar_intervalo(self.base, self.base)
            self.g.buscar_prefixo("prova")
            self.g.buscar_titulo("prova de cálculo")
            self.g.buscar_conteudo("álgebra")
            self.g.mais_prioritaria()
            salvar.assert_not_called()
        self.verificar_invariantes()

    def test_dependencias_so_modificam_grafo(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório")
        e = self.g._estado
        with (
            patch.object(e.tarefas, "inserir") as hash_i,
            patch.object(e.avl, "inserir") as avl_i,
            patch.object(e.avl, "remover") as avl_r,
            patch.object(e.heap, "atualizar") as heap_a,
            patch.object(e.trie, "inserir") as trie_i,
            patch.object(e.trie, "remover") as trie_r,
            patch.object(e.grafo, "adicionar_dependencia", wraps=e.grafo.adicionar_dependencia) as grafo_i,
        ):
            self.g.adicionar_dependencia(a.id, b.id)
            grafo_i.assert_called_once_with(a.id, b.id)
            for mock in (hash_i, avl_i, avl_r, heap_a, trie_i, trie_r):
                mock.assert_not_called()
        self.assertIs(self.g._estado, e)
        self.assertEqual(self.g.dependencias(b.id), [a.id])
        self.verificar_invariantes()

    def test_status_e_heap(self):
        a = self.criar(prioridade=1)
        b = self.criar("Seminário", prioridade=2)
        self.g.editar(a.id, status=Status.EM_ANDAMENTO)
        self.assertEqual(self.g.mais_prioritaria().id, a.id)
        self.g.editar(a.id, status=Status.CONCLUIDA)
        self.assertEqual(self.g.mais_prioritaria().id, b.id)
        self.g.editar(a.id, prazo=self.base + timedelta(days=2), prioridade=3)
        self.assertEqual(self.ids(self.g.fila_prioridades()), [b.id])
        self.g.editar(a.id, status=Status.PENDENTE)
        self.assertEqual(sorted(self.ids(self.g.fila_prioridades())), [a.id, b.id])
        self.verificar_invariantes()

    def test_status_e_dependencias_editados_juntos(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", status=Status.CONCLUIDA)
        # Mudança conjunta válida: reabrir e adicionar pré-requisito pendente.
        b = self.g.editar(b.id, status=Status.PENDENTE, dependencias=[a.id])
        self.assertFalse(b.concluida)
        self.assertEqual(self.g.dependencias(b.id), [a.id])
        # Concluir enquanto remove o pré-requisito também é válido.
        b = self.g.editar(b.id, status=Status.CONCLUIDA, dependencias=[])
        self.assertTrue(b.concluida)
        self.assertEqual(self.g.dependencias(b.id), [])
        self.verificar_invariantes()

    def test_ciclo_status_e_exclusao_invalidos_nao_mutam_nem_salvam(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", dependencias=[a.id])
        c = self.criar("Entrega", dependencias=[b.id])
        antes = self.retrato()
        original = self.caminho.read_bytes()
        estado = self.g._estado
        with patch.object(self.g._persistencia, "salvar") as salvar:
            with self.assertRaisesRegex(ValueError, "ciclo"):
                self.g.adicionar_dependencia(c.id, a.id)
            with self.assertRaises(ValueError):
                self.g.editar(c.id, status=Status.CONCLUIDA)
            with self.assertRaises(ValueError):
                self.g.excluir(a.id)
            with self.assertRaises(ValueError):
                self.g.editar(a.id, dependencias=[a.id])
            with self.assertRaises(KeyError):
                self.g.editar(a.id, dependencias=[999])
            with self.assertRaises(ValueError):
                self.g.editar(c.id, dependencias=[b.id, b.id])
            salvar.assert_not_called()
        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertIs(self.g._estado, estado)
        self.verificar_invariantes()

    def test_bloqueia_prerequisito_pendente_em_concluida_e_reabertura(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", status=Status.CONCLUIDA)
        with self.assertRaises(ValueError):
            self.g.adicionar_dependencia(a.id, b.id)
        self.g.editar(a.id, status=Status.CONCLUIDA)
        self.g.adicionar_dependencia(a.id, b.id)
        with self.assertRaises(ValueError):
            self.g.editar(a.id, status=Status.PENDENTE)
        self.g.remover_dependencia(a.id, b.id)
        self.g.editar(a.id, status=Status.PENDENTE)
        self.verificar_invariantes()

    def test_exclusao_limpa_entradas_e_preserva_pre_requisitos(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", dependencias=[a.id])
        c = self.criar("Entrega", dependencias=[b.id])
        self.g.excluir(c.id)
        self.assertEqual(self.g.dependentes(b.id), [])
        self.g.excluir(b.id)
        self.assertEqual(self.g.dependentes(a.id), [])
        self.assertEqual(self.g.listar(), [a])
        self.verificar_invariantes()

    def test_rollback_falha_apos_mutacao_da_avl(self):
        a = self.criar()
        self.criar("Seminário", prioridade=1)
        antes = self.retrato()
        original = self.caminho.read_bytes()
        estado = self.g._estado
        inserir = estado.avl.inserir

        def falhar(prazo, ident):
            inserir(prazo, ident)
            raise RuntimeError("falha após inserir AVL")

        with patch.object(estado.avl, "inserir", side_effect=falhar):
            with self.assertRaisesRegex(RuntimeError, "falha após"):
                self.g.editar(a.id, titulo="Alterado", prazo=self.base + timedelta(days=3), prioridade=1)

        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertIsNot(self.g._estado, estado)
        self.assertEqual(self.g.buscar_prefixo("alterado"), [])
        self.verificar_invariantes()
        self.g.editar(a.id, descricao="Depois da recuperação")
        self.assertEqual(self.g.buscar(a.id).descricao, "Depois da recuperação")

    def test_rollback_falha_apos_alterar_ultima_dependencia(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", status=Status.CONCLUIDA)
        antes = self.retrato()
        original = self.caminho.read_bytes()
        e = self.g._estado
        adicionar = e.grafo.adicionar_dependencia

        def falhar(prerequisito, dependente):
            adicionar(prerequisito, dependente)
            raise RuntimeError("falha depois de adicionar dependência")

        with patch.object(e.grafo, "adicionar_dependencia", side_effect=falhar):
            with self.assertRaisesRegex(RuntimeError, "falha depois"):
                self.g.editar(
                    b.id, titulo="Alterado", descricao="Alterado",
                    prazo=self.base + timedelta(days=4), prioridade=1,
                    status=Status.PENDENTE, dependencias=[a.id],
                )
        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertTrue(self.g.buscar(b.id).concluida)
        self.assertEqual(self.g.dependencias(b.id), [])
        self.verificar_invariantes()

    def test_rollback_falha_de_exclusao_apos_grafo(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", dependencias=[a.id])
        antes = self.retrato()
        original = self.caminho.read_bytes()
        with patch.object(self.g._estado.trie, "remover", side_effect=RuntimeError("falha Trie")):
            with self.assertRaisesRegex(RuntimeError, "falha Trie"):
                self.g.excluir(b.id)
        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertEqual(self.g.dependentes(a.id), [b.id])
        self.verificar_invariantes()

    def test_rollback_falha_ao_substituir_json(self):
        a = self.criar("Pesquisa")
        b = self.criar("Relatório", dependencias=[a.id])
        antes = self.retrato()
        original = self.caminho.read_bytes()
        with patch("servicos.persistencia.os.replace", side_effect=OSError("falha no replace")):
            with self.assertRaisesRegex(OSError, "replace"):
                self.g.editar(b.id, titulo="Alterado", prioridade=1, dependencias=[])
        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertEqual(list(self.caminho.parent.iterdir()), [self.caminho])
        self.assertEqual(self.g.dependentes(a.id), [b.id])
        self.verificar_invariantes()

    def test_rollback_falha_durante_escrita_temporaria(self):
        a = self.criar()
        original = self.caminho.read_bytes()

        def escrever_parcialmente(dados, arquivo, **kwargs):
            arquivo.write('{"versao":')
            raise OSError("Disco cheio simulado")

        with patch("servicos.persistencia.json.dump", side_effect=escrever_parcialmente):
            with self.assertRaisesRegex(OSError, "Disco cheio"):
                self.g.editar(a.id, descricao="Alterado")
        self.assertEqual(self.g.buscar(a.id), a)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertEqual(list(self.caminho.parent.iterdir()), [self.caminho])
        self.verificar_invariantes()

    def test_rollback_falha_ao_sincronizar_temporario(self):
        a = self.criar()
        original = self.caminho.read_bytes()
        with patch("servicos.persistencia.os.fsync", side_effect=OSError("falha fsync")):
            with self.assertRaisesRegex(OSError, "fsync"):
                self.g.editar(a.id, descricao="Alteração")
        self.assertEqual(self.g.buscar(a.id), a)
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertEqual(list(self.caminho.parent.iterdir()), [self.caminho])
        self.verificar_invariantes()

    def test_rollback_primeiro_uso_sem_json_falha_estrutura(self):
        with patch.object(self.g._estado.trie, "inserir", side_effect=RuntimeError("falha")):
            with self.assertRaises(RuntimeError):
                self.criar()
        self.assertFalse(self.caminho.exists())
        self.assertEqual(self.g.listar(), [])
        self.verificar_invariantes()
        self.assertEqual(self.criar().id, 1)

    def test_rollback_primeiro_uso_sem_json_falha_salvamento(self):
        with patch("servicos.persistencia.os.replace", side_effect=OSError("falha")):
            with self.assertRaises(OSError):
                self.criar()
        self.assertFalse(self.caminho.exists())
        self.assertEqual(self.g.listar(), [])
        self.assertEqual(list(self.caminho.parent.iterdir()), [])
        self.verificar_invariantes()
        self.assertEqual(self.criar().id, 1)

    def test_bloqueio_quando_recuperacao_falha(self):
        a = self.criar()
        original = self.caminho.read_bytes()
        with (
            patch.object(self.g._persistencia, "salvar", side_effect=OSError("falha no save")),
            patch.object(self.g._persistencia, "carregar", side_effect=OSError("falha na leitura")),
        ):
            with self.assertRaises(ErroRecuperacao):
                self.g.editar(a.id, descricao="não confirmado")
        for operacao in (self.g.listar, lambda: self.g.buscar(a.id), self.criar, lambda: self.g.excluir(a.id)):
            with self.assertRaises(ErroRecuperacao):
                operacao()
        self.assertEqual(self.caminho.read_bytes(), original)
        self.assertEqual(GerenciadorTarefas(self.caminho).buscar(a.id), a)

    def test_bloqueio_se_json_confirmado_desaparecer_em_falha(self):
        a = self.criar()
        self.caminho.unlink()
        with patch.object(self.g._persistencia, "salvar", side_effect=OSError("falha")):
            with self.assertRaises(ErroRecuperacao):
                self.g.editar(a.id, prioridade=1)
        with self.assertRaises(ErroRecuperacao):
            self.g.listar()

    def test_reinicio_reconstroi_todas_as_estruturas(self):
        a = self.criar("Pesquisa", status=Status.CONCLUIDA)
        b = self.criar("Relatório", dependencias=[a.id], prioridade=1)
        c = self.criar("Relatório", descricao="Árvore AVL", prazo=self.base - timedelta(days=1))
        self.g.adicionar_dependencia(b.id, c.id)
        antes = self.retrato()
        self.g = GerenciadorTarefas(self.caminho)
        self.assertEqual(self.retrato(), antes)
        self.assertEqual(self.g.dependentes(a.id), [b.id])
        self.assertEqual(self.ids(self.g.buscar_conteudo("arvore")), [c.id])
        self.verificar_invariantes()

    def test_json_corrompido_nao_sobrescrito(self):
        self.caminho.parent.mkdir()
        original = b'{"tarefas":'
        self.caminho.write_bytes(original)
        with self.assertRaises(ErroPersistencia):
            GerenciadorTarefas(self.caminho)
        self.assertEqual(self.caminho.read_bytes(), original)

    def test_json_inconsistente_nao_e_carregado(self):
        a = self.criar()
        b = self.criar("Relatório")
        base = json.loads(self.caminho.read_text(encoding="utf-8"))
        casos = (
            {"proximo_id": 1},
            {"dependencias": [[a.id, b.id], [b.id, a.id]]},
            {"dependencias": [[a.id, 999]]},
            {"dependencias": [[a.id, b.id], [a.id, b.id]]},
            {"tarefas": [base["tarefas"][0], base["tarefas"][0]]},
            {"versao": 999},
            {"dependencias": [[a.id, b.id]], "tarefas": [
                base["tarefas"][0], {**base["tarefas"][1], "status": "concluída"}
            ]},
        )
        for alteracao in casos:
            with self.subTest(alteracao=alteracao):
                self.caminho.write_text(json.dumps({**base, **alteracao}), encoding="utf-8")
                original = self.caminho.read_bytes()
                with self.assertRaises(ErroPersistencia):
                    GerenciadorTarefas(self.caminho)
                self.assertEqual(self.caminho.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
