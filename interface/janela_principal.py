"""Janela principal: navegação, feedback e atualização centralizada."""
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as tb
from interface import tema as t
from interface.componentes import frame,texto,botao
from interface.formulario_tarefa import FormularioTarefa
from interface.telas.dashboard import Dashboard
from interface.telas.tarefas import MinhasTarefas
from interface.telas.calendario import Calendario
from interface.telas.prioridades import Prioridades
from interface.telas.dependencias import Dependencias
from interface.telas.estruturas import Estruturas
from servicos.gerenciador import ErroRecuperacao
from servicos.persistencia import ErroPersistencia


class Aplicativo:
    telas={
        "Dashboard":Dashboard,"Minhas tarefas":MinhasTarefas,"Calendário":Calendario,
        "Prioridades":Prioridades,"Dependências":Dependencias,"Estruturas de dados":Estruturas,
    }

    def __init__(self,gerenciador,root=None):
        self.gerenciador=gerenciador
        self.root=root or tb.Window(themename="litera")
        t.configurar(self.root)
        self.root.title("Agenda Acadêmica")
        self.root.minsize(950,630)
        sw,sh=self.root.winfo_screenwidth(),self.root.winfo_screenheight()
        w,h=min(1200,sw-40),min(790,sh-90)
        self.root.geometry(f"{max(950,w)}x{max(630,h)}+{max(0,(sw-w)//2)}+{max(0,(sh-h)//2)}")
        self.root.columnconfigure(1,weight=1)
        self.root.rowconfigure(0,weight=1)
        self.sidebar=frame(self.root,t.LATERAL,width=218)
        self.sidebar.grid(row=0,column=0,sticky="ns")
        self.sidebar.pack_propagate(False)
        marca=frame(self.sidebar,t.LATERAL,padx=17,pady=25);marca.pack(fill="x")
        logo=tk.Canvas(marca,width=34,height=34,bg=t.LATERAL,bd=0,highlightthickness=0);logo.pack(side="left",padx=(0,9))
        logo.create_rectangle(1,1,33,33,fill=t.PRIMARIA,outline="")
        logo.create_line(8,12,17,8,26,12,17,16,8,12,fill=t.BRANCO,width=2)
        logo.create_line(11,15,11,21,17,24,23,21,23,15,fill=t.BRANCO,width=2)
        tit=frame(marca,t.LATERAL);tit.pack(side="left")
        texto(tit,"Agenda",tamanho=17,peso="bold",cor=t.BRANCO).pack(anchor="w")
        texto(tit,"ACADÊMICA",tamanho=8,peso="bold",cor="#A5B4FC").pack(anchor="w")
        frame(self.sidebar,"#344155",height=1).pack(fill="x",padx=14,pady=(0,13))
        self.nav=frame(self.sidebar,t.LATERAL,padx=10);self.nav.pack(fill="x")
        self.pagina=None;self.tela=None
        roda=frame(self.sidebar,t.LATERAL,padx=18,pady=20);roda.pack(side="bottom",fill="x")
        texto(roda,"Estrutura de Dados II",tamanho=9,peso="bold",cor="#D5DFEE").pack(anchor="w")
        texto(roda,"Armazenamento local · JSON",tamanho=8,cor="#94A3B8",wraplength=175).pack(anchor="w",pady=(4,0))
        principal=frame(self.root,t.FUNDO);principal.grid(row=0,column=1,sticky="nsew")
        self.status=texto(principal,"Pronto",cor=t.MUTED,tamanho=9,bg="#E8EDF5",padx=20,pady=8)
        self.status.pack(side="bottom",fill="x")
        self.conteudo=frame(principal,t.FUNDO,padx=24,pady=22);self.conteudo.pack(fill="both",expand=True)
        self.root.protocol("WM_DELETE_WINDOW",self.root.destroy)
        self.root.bind("<Control-n>",lambda _:self.nova_tarefa())
        self.root.bind("<F5>",lambda _:self.atualizar("Dados atualizados."))
        self.navegar("Dashboard")

    def navegar(self,nome):
        if nome not in self.telas:return
        if self.tela is not None:self.tela.destroy()
        self.pagina=nome
        for w in self.nav.winfo_children():w.destroy()
        simbolos=("▦","☷","▣","⚑","⇄","◇")
        for (rotulo,classe),simbolo in zip(self.telas.items(),simbolos):
            b=botao(self.nav,f"{simbolo}   {rotulo}",lambda n=rotulo:self.navegar(n),"nav_ativo" if nome==rotulo else "nav",anchor="w")
            b.pack(fill="x",pady=2)
        try:
            self.tela=self.telas[nome](self.conteudo,self)
            self.tela.pack(fill="both",expand=True)
        except Exception as e:
            self.tela=None
            self.erro(e)

    def feedback(self,mensagem):
        self.status.configure(text=mensagem,fg=t.MUTED)

    def erro(self,erro,parent=None):
        if isinstance(erro,ErroRecuperacao):mensagem=str(erro)
        elif isinstance(erro,ErroPersistencia):mensagem=str(erro)
        elif isinstance(erro,KeyError):mensagem="O registro ou a relação não existe mais. Atualize a tela."
        elif isinstance(erro,OSError):mensagem="Não foi possível salvar ou acessar os dados. Verifique o espaço e as permissões do arquivo. A operação não foi confirmada."
        elif isinstance(erro,(ValueError,TypeError)):mensagem=str(erro) or "Confira os campos informados."
        else:mensagem=f"A operação não foi concluída: {erro}"
        self.status.configure(text=mensagem,fg=t.VERMELHO)
        messagebox.showerror("Não foi possível concluir",mensagem,parent=parent or self.root)

    def operacao(self,acao,mensagem):
        try:
            resultado=acao()
        except Exception as erro:
            self.erro(erro);return None
        self.atualizar(mensagem)
        return resultado

    def atualizar(self,mensagem="Dados atualizados."):
        try:
            if self.tela:self.tela.atualizar()
            self.feedback(mensagem)
        except Exception as erro:self.erro(erro)

    def nova_tarefa(self):
        try:return FormularioTarefa(self)
        except Exception as erro:self.erro(erro)

    def editar_tarefa(self,ident):
        try:return FormularioTarefa(self,self.gerenciador.buscar(ident))
        except Exception as erro:self.erro(erro)

    def excluir_tarefa(self,ident):
        try:
            tarefa=self.gerenciador.buscar(ident)
            ids=self.gerenciador.dependentes(ident)
            if ids:
                nomes=", ".join(f"#{i} {self.gerenciador.buscar(i).titulo}" for i in ids)
                raise ValueError("Esta tarefa possui dependentes: "+nomes+". Remova as relações na tela Dependências antes de excluí-la.")
            if messagebox.askyesno("Excluir tarefa",f'Excluir "{tarefa.titulo}"? Esta ação não pode ser desfeita diretamente.',parent=self.root):
                self.operacao(lambda:self.gerenciador.excluir(ident),"Tarefa excluída.")
        except Exception as erro:self.erro(erro)

    def executar(self):
        self.root.mainloop()
