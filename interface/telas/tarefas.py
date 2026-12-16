import tkinter as tk
from tkinter import ttk
from datetime import date
from interface import tema as t
from interface.componentes import frame,texto,botao,cartao,Tabela
from .base import Tela


class MinhasTarefas(Tela):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Minhas tarefas","Cadastre, encontre e gerencie suas atividades acadêmicas.")
        botao(self.acoes,"+ Nova tarefa",app.nova_tarefa).pack(side="right")
        busca=cartao(self.corpo,padx=14,pady=12);busca.pack(fill="x",pady=(0,13))
        busca.columnconfigure(1,weight=1)
        self.modo=tk.StringVar(value="Conteúdo (KMP)")
        self.termo=tk.StringVar()
        self.disciplina=tk.StringVar(value="Todas")
        self.status=tk.StringVar(value="Todos")
        self.prioridade=tk.StringVar(value="Todas")
        self.tipo=tk.StringVar(value="Todos")
        ttk.Combobox(busca,textvariable=self.modo,values=("Conteúdo (KMP)","Prefixo (Trie)","Título exato (Trie)","ID (Hash)"),state="readonly",width=19).grid(row=0,column=0,sticky="ew",padx=(0,8))
        campo=ttk.Entry(busca,textvariable=self.termo)
        campo.grid(row=0,column=1,sticky="ew",padx=(0,8))
        campo.bind("<Return>",lambda _:self.atualizar())
        botao(busca,"Pesquisar",self.atualizar).grid(row=0,column=2,sticky="ew",padx=(0,8))
        botao(busca,"Limpar",self.limpar_filtros,"secundario").grid(row=0,column=3,sticky="ew")
        filtros=frame(busca,t.BRANCO);filtros.grid(row=1,column=0,columnspan=4,sticky="ew",pady=(12,0))
        self.combos={}
        for i,(key,label,var,values) in enumerate((
            ("disciplina","Disciplina",self.disciplina,("Todas",)),
            ("tipo","Tipo",self.tipo,("Todos",)),
            ("status","Status",self.status,("Todos","pendente","em andamento","concluída")),
            ("prioridade","Prioridade",self.prioridade,("Todas","Alta","Média","Baixa")),
        )):
            filtros.columnconfigure(i,weight=1,uniform="filtros")
            bloco=frame(filtros,t.BRANCO);bloco.grid(row=0,column=i,sticky="ew",padx=(0,8) if i<3 else 0)
            texto(bloco,label,tamanho=9,cor=t.MUTED).pack(anchor="w",pady=(0,3))
            combo=ttk.Combobox(bloco,textvariable=var,values=values,state="readonly",width=10)
            combo.pack(fill="x")
            combo.bind("<<ComboboxSelected>>",lambda _:self.atualizar())
            self.combos[key]=combo

        card=cartao(self.corpo,padx=12,pady=12);card.pack(fill="both",expand=True)
        topo=frame(card,t.BRANCO);topo.pack(fill="x",pady=(0,8))
        self.contagem=texto(topo,"",peso="bold",tamanho=11);self.contagem.pack(side="left")
        self.tabela=Tabela(card,(
            ("id","ID",55,False),("titulo","Título",250,True),("disc","Disciplina",130,True),
            ("tipo","Tipo",90,True),("prazo","Prazo",105,False),("prior","Prioridade",90,False),("status","Status",115,False),
        ))
        self.tabela.tree.bind("<Double-1>",lambda _:self.editar())
        self.tabela.tree.bind("<<TreeviewSelect>>",lambda _:self.selecao())
        acoes=frame(card,t.BRANCO);acoes.pack(side="bottom",fill="x",pady=(10,0))
        self.info=texto(acoes,"Selecione uma atividade",cor=t.MUTED,tamanho=9);self.info.pack(side="left",fill="x",expand=True)
        self.b_editar=botao(acoes,"Editar",self.editar,"secundario")
        self.b_editar.pack(side="right")
        self.b_excluir=botao(acoes,"Excluir",self.excluir,"perigo")
        self.b_excluir.pack(side="right",padx=(0,8))
        self.tabela.pack(fill="both",expand=True)
        self.atualizar()

    def limpar_filtros(self):
        self.termo.set("");self.disciplina.set("Todas");self.tipo.set("Todos");self.status.set("Todos");self.prioridade.set("Todas")
        self.atualizar()

    def atualizar(self):
        try:
            todas=self.g.listar()
            disciplinas=["Todas"]+sorted({x.disciplina for x in todas})
            tipos=["Todos"]+sorted({x.tipo for x in todas})
            for key,values,var in (("disciplina",disciplinas,self.disciplina),("tipo",tipos,self.tipo)):
                self.combos[key].configure(values=values)
                if var.get() not in values:var.set(values[0])
            termo=self.termo.get().strip();modo=self.modo.get()
            if termo:
                if modo=="ID (Hash)":
                    try: tarefas=[self.g.buscar(int(termo))]
                    except KeyError: tarefas=[]
                    except ValueError: raise ValueError("Digite um ID numérico.") from None
                elif modo=="Prefixo (Trie)": tarefas=self.g.buscar_prefixo(termo)
                elif modo=="Título exato (Trie)": tarefas=self.g.buscar_titulo(termo)
                else: tarefas=self.g.buscar_conteudo(termo)
            else: tarefas=todas
            tarefas=[x for x in tarefas if (self.disciplina.get()=="Todas" or x.disciplina==self.disciplina.get())
                     and (self.tipo.get()=="Todos" or x.tipo==self.tipo.get())
                     and (self.status.get()=="Todos" or x.status.value==self.status.get())
                     and (self.prioridade.get()=="Todas" or t.PRIORIDADES[x.prioridade]==self.prioridade.get())]
            self.contagem.configure(text=f"{len(tarefas)} atividade(s)" if tarefas else "Nenhuma atividade encontrada")
            self.tabela.preencher((x.id,(x.id,x.titulo,x.disciplina,x.tipo,x.prazo.strftime("%d/%m/%Y"),t.PRIORIDADES[x.prioridade],x.status.value),"concluida" if x.concluida else "atrasada" if x.prazo<date.today() else "") for x in tarefas)
            self.selecao()
        except Exception as erro:self.app.erro(erro)

    def selecao(self):
        ativo=self.tabela.selecionado()
        for b in (self.b_editar,self.b_excluir):b.configure(state="normal" if ativo else "disabled")
        self.info.configure(text=f"ID selecionado: {ativo}" if ativo else "Selecione uma atividade")

    def editar(self):
        ident=self.tabela.selecionado()
        if ident:self.app.editar_tarefa(int(ident))

    def excluir(self):
        ident=self.tabela.selecionado()
        if ident:self.app.excluir_tarefa(int(ident))
