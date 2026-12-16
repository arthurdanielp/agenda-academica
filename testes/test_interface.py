"""Teste de integração da GUI. Precisa de Tk/ttkbootstrap e uma tela gráfica."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from modelos.tarefa import Status
from servicos.gerenciador import GerenciadorTarefas


class TestInterface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            import ttkbootstrap as tb
        except ImportError as exc:
            raise unittest.SkipTest(f"Dependências gráficas ausentes: {exc}")
        try:
            cls.root = tb.Window(themename="litera")
        except tk.TclError as exc:
            raise unittest.SkipTest(f"Tela gráfica indisponível: {exc}")
        cls.addClassCleanup(cls.root.destroy)

    def test_navegacao_crud_busca_dependencias_e_visualizacoes(self):
        from interface.janela_principal import Aplicativo
        from tkinter import messagebox

        with tempfile.TemporaryDirectory() as d:
            g = GerenciadorTarefas(Path(d)/"tarefas.json")
            app = Aplicativo(g,self.root)
            root = self.root
            erros = []
            with patch.object(messagebox,"showerror",side_effect=lambda *a,**kw: erros.append(a)), patch.object(messagebox,"askyesno",return_value=True):
                root.update()
                for nome in app.telas:
                    app.navegar(nome)
                    root.update()
                    self.assertIsNotNone(app.tela,nome)
                    if nome == "Estruturas de dados":
                        for modo in app.tela.nomes:
                            app.tela.modo.set(modo)
                            app.tela.atualizar()
                            root.update()
                self.assertEqual(erros, [])

                app.navegar("Minhas tarefas")
                f=app.nova_tarefa()
                root.update()
                f.vars["prazo"].set("32/99/2026")
                f.salvar()
                self.assertEqual(len(erros),1)
                self.assertEqual(g.listar(),[])
                erros.clear()
                for campo,valor in (("titulo","Árvore AVL"),("disciplina","ED II"),
                                    ("tipo","Trabalho"),("prazo",date.today().strftime("%d/%m/%Y")),("prioridade","Alta")):
                    f.vars[campo].set(valor)
                f.descricao.insert("1.0","ABABABC e rotações")
                f.salvar()
                root.update()
                a=g.listar()[0]
                self.assertEqual(app.tela.tabela.tree.get_children(),(str(a.id),))
                b=g.criar("Relatório final","Escrever relatório","ED II","Trabalho",date.today()+timedelta(days=1))
                c=g.criar("Prova de Cálculo","Derivadas","Cálculo","Prova",date.today()+timedelta(days=2),prioridade=1)
                app.atualizar()
                for nome in app.telas:
                    app.navegar(nome)
                    root.update()
                    self.assertIsNotNone(app.tela,nome)
                    if nome == "Minhas tarefas":
                        app.tela.termo.set("calculo")
                        app.tela.atualizar()
                        root.update()
                        self.assertEqual(app.tela.tabela.tree.get_children(),(str(c.id),))
                        app.tela.limpar_filtros()
                    if nome == "Calendário":
                        app.tela.hoje()
                        app.tela.mudar_mes(1)
                        app.tela.mudar_mes(-1)
                    if nome == "Estruturas de dados":
                        for modo in app.tela.nomes:
                            app.tela.modo.set(modo)
                            app.tela.atualizar()
                            root.update()
                            if modo=="Grafo / DFS":
                                app.tela.executar_dfs()
                            if modo=="KMP":
                                app.tela.tarefa_kmp.set(next(k for k,v in app.tela.opcoes_kmp.items() if v==a.id))
                                app.tela.campo.set("Descrição")
                                app.tela.termo.set("ABABC")
                                app.tela.executar_kmp()
                                self.assertTrue(app.tela.kmp.encontrou)
                                app.tela.mover_passo(1)
                    for tamanho in ("950x630","1200x790"):
                        root.geometry(tamanho)
                        root.update()
                        if nome == "Minhas tarefas":
                            self.assertTrue(app.tela.b_editar.winfo_ismapped())
                            self.assertTrue(app.tela.b_excluir.winfo_ismapped())

                app.navegar("Dependências")
                tela=app.tela
                tela.origem.set(next(k for k,v in tela.opcoes.items() if v==a.id))
                tela.destino.set(next(k for k,v in tela.opcoes.items() if v==b.id))
                tela.adicionar()
                root.update()
                self.assertIn((a.id,b.id),g.arestas())
                self.assertIn(f"{a.id}:{b.id}",tela.tabela.tree.get_children())
                tela.origem.set(next(k for k,v in tela.opcoes.items() if v==b.id))
                tela.destino.set(next(k for k,v in tela.opcoes.items() if v==a.id))
                tela.adicionar()  # ciclo
                self.assertEqual(len(erros),1)
                erros.clear()
                self.assertEqual(g.arestas(),[(a.id,b.id)])
                app.excluir_tarefa(a.id)  # exclusão restrita
                self.assertEqual(len(erros),1)
                erros.clear()
                tela.tabela.tree.selection_set(f"{a.id}:{b.id}")
                tela.remover()
                root.update()
                self.assertEqual(g.arestas(),[])

                app.navegar("Minhas tarefas")
                f=app.editar_tarefa(a.id)
                root.update()
                f.vars["titulo"].set("Árvore AVL revisada")
                f.vars["status"].set(Status.CONCLUIDA.value)
                f.salvar()
                root.update()
                self.assertEqual(g.buscar(a.id).titulo,"Árvore AVL revisada")
                self.assertNotIn(a.id,g.visualizar_heap().vetor)
                app.tela.tabela.tree.selection_set(str(a.id))
                app.tela.excluir()
                root.update()
                self.assertNotIn(str(a.id),app.tela.tabela.tree.get_children())
                self.assertEqual(erros,[])
                self.assertEqual({x.id for x in g.listar()},{b.id,c.id})
                self.assertEqual(GerenciadorTarefas(Path(d)/"tarefas.json").listar(),g.listar())


if __name__ == "__main__":
    unittest.main()
