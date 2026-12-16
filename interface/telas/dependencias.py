import tkinter as tk
from tkinter import ttk, messagebox
from interface import tema as t
from interface.componentes import frame,texto,botao,cartao,Tabela,Diagrama
from interface.diagramas import desenhar_grafo
from .base import Tela


class Dependencias(Tela):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Dependências","Conecte pré-requisitos às atividades que dependem deles.")
        self.origem=tk.StringVar()
        self.destino=tk.StringVar()
        self.opcoes={}
        controles=cartao(self.corpo,padx=12,pady=12);controles.pack(fill="x",pady=(0,12))
        controles.columnconfigure(0,weight=1)
        controles.columnconfigure(2,weight=1)
        for col,label,variavel in ((0,"Pré-requisito",self.origem),(2,"Tarefa dependente",self.destino)):
            bloco=frame(controles,t.BRANCO);bloco.grid(row=0,column=col,sticky="ew")
            texto(bloco,label,cor=t.MUTED,tamanho=9,peso="bold").pack(anchor="w",pady=(0,4))
            combo=ttk.Combobox(bloco,textvariable=variavel,state="readonly",width=15)
            combo.pack(fill="x")
            combo.bind("<<ComboboxSelected>>",lambda _:self.info_selecao())
            if col==0:self.combo_origem=combo
            else:self.combo_destino=combo
        texto(controles,"→",tamanho=18,cor=t.PRIMARIA_ESCURO).grid(row=0,column=1,padx=10,pady=(16,0))
        self.b_adicionar=botao(controles,"Adicionar relação",self.adicionar)
        self.b_adicionar.grid(row=0,column=3,padx=(10,0),pady=(16,0))
        self.info=texto(controles,"",cor=t.MUTED,tamanho=9,wraplength=620,justify="left")
        self.info.grid(row=1,column=0,columnspan=4,sticky="ew",pady=(10,0))
        painel=frame(self.corpo);painel.pack(fill="both",expand=True)
        painel.rowconfigure(0,weight=2);painel.rowconfigure(1,weight=1);painel.columnconfigure(0,weight=1)
        grafo=cartao(painel,padx=10,pady=10);grafo.grid(row=0,column=0,sticky="nsew",pady=(0,10))
        texto(grafo,"Grafo de tarefas  •  clique em um vértice para selecioná-lo",peso="bold",tamanho=11).pack(anchor="w",pady=(0,6))
        self.diagrama=Diagrama(grafo,altura=180);self.diagrama.pack(fill="both",expand=True)
        rel=cartao(painel,padx=10,pady=10);rel.grid(row=1,column=0,sticky="nsew")
        topo=frame(rel,t.BRANCO);topo.pack(fill="x",pady=(0,5))
        texto(topo,"Relações cadastradas",peso="bold").pack(side="left")
        self.b_remover=botao(topo,"Remover relação",self.remover,"perigo");self.b_remover.pack(side="right")
        self.tabela=Tabela(rel,(("a","Pré-requisito",235,True),("b","Dependente",235,True),("estado","Situação",130,True)),altura=3)
        self.tabela.pack(fill="both",expand=True)
        self.tabela.tree.bind("<<TreeviewSelect>>",lambda _:self.b_remover.configure(state="normal" if self.tabela.selecionado() else "disabled"))
        self.atualizar()

    def info_selecao(self):
        ident=self.opcoes.get(self.destino.get())
        if ident is None:
            self.info.configure(text="Escolha as duas tarefas para criar uma relação.")
            return
        deps=self.g.dependencias(ident)
        bloqueadas=[i for i in deps if not self.g.buscar(i).concluida]
        self.info.configure(text=f"Tarefa #{ident}: "+("aguarda "+", ".join(f"#{x}" for x in bloqueadas) if bloqueadas else "nenhum pré-requisito pendente."),fg=t.AMARELO if bloqueadas else t.MUTED)

    def atualizar(self):
        vis=self.g.visualizar_grafo()
        self.opcoes={f"#{x.id}  {x.titulo}":x.id for x in vis.tarefas}
        valores=tuple(self.opcoes)
        self.combo_origem.configure(values=valores)
        self.combo_destino.configure(values=valores)
        if self.origem.get() not in valores:self.origem.set(valores[0] if valores else "")
        if self.destino.get() not in valores:self.destino.set(valores[1] if len(valores)>1 else valores[0] if valores else "")
        self.b_adicionar.configure(state="normal" if len(valores)>1 else "disabled")
        self.info_selecao()
        desenhar_grafo(self.diagrama,vis,selecionar=self.selecionar_vertice)
        tarefas={x.id:x for x in vis.tarefas}
        self.tabela.preencher((f"{a}:{b}",(f"#{a} {tarefas[a].titulo}",f"#{b} {tarefas[b].titulo}","Liberada" if tarefas[a].concluida else "Aguardando"),"") for a,b in vis.arestas)
        self.b_remover.configure(state="normal" if self.tabela.selecionado() else "disabled")

    def selecionar_vertice(self,ident):
        for rotulo,i in self.opcoes.items():
            if i==ident:self.destino.set(rotulo);break
        self.info_selecao()

    def adicionar(self):
        a,b=self.opcoes.get(self.origem.get()),self.opcoes.get(self.destino.get())
        if a is None or b is None:return
        self.app.operacao(lambda:self.g.adicionar_dependencia(a,b),"Dependência adicionada.")

    def remover(self):
        ident=self.tabela.selecionado()
        if not ident:return
        a,b=map(int,ident.split(":"))
        if messagebox.askyesno("Remover relação",f"Remover a dependência #{a} → #{b}? As tarefas serão mantidas.",parent=self.app.root):
            self.app.operacao(lambda:self.g.remover_dependencia(a,b),"Relação removida.")
