import tkinter as tk
from tkinter import ttk
from interface import tema as t
from interface.componentes import frame,texto,botao,cartao,Diagrama,Tabela,limpar
from interface.diagramas import desenhar_arvore,desenhar_hash,desenhar_grafo
from .base import Tela


class Estruturas(Tela):
    nomes=("Tabela Hash","Árvore AVL","Min-Heap","Trie","Grafo / DFS","KMP")
    def __init__(self,parent,app):
        super().__init__(parent,app,"Estruturas de dados","Explore os índices reais do sistema, sem alterar os nós.")
        self.modo=tk.StringVar(value=self.nomes[0])
        barra=cartao(self.corpo,padx=10,pady=8);barra.pack(fill="x",pady=(0,12))
        texto(barra,"Estrutura",cor=t.MUTED,tamanho=10,peso="bold").pack(side="left",padx=(0,8))
        combo=ttk.Combobox(barra,textvariable=self.modo,values=self.nomes,state="readonly",width=20)
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>",lambda _:self.atualizar())
        botao(barra,"Atualizar visualização",self.atualizar,"secundario").pack(side="right")
        self.area=frame(self.corpo);self.area.pack(fill="both",expand=True)
        self.termo=tk.StringVar(value="")
        self.campo=tk.StringVar(value="Título")
        self.tarefa_kmp=tk.StringVar()
        self.origem_dfs=tk.StringVar()
        self.passo=0
        self.kmp=None
        self.atualizar()

    def atualizar(self):
        limpar(self.area)
        self.kmp=None
        modo=self.modo.get()
        if modo=="KMP":
            self.mostrar_kmp()
            return
        if modo=="Tabela Hash":
            vis=self.g.visualizar_hash()
            self._intro("Tabela Hash • encadeamento separado",f"{vis.tamanho} elemento(s)  ·  capacidade {vis.capacidade}  ·  fator de carga {vis.fator_carga:.3f}  ·  h(ID) = ID % {vis.capacidade}")
            d=Diagrama(self.area);d.pack(fill="both",expand=True)
            desenhar_hash(d,vis)
            return
        if modo=="Grafo / DFS":
            self.mostrar_grafo()
            return
        if modo=="Árvore AVL":
            arvore=self.g.visualizar_avl()
            self._intro("Árvore AVL • chave (prazo, ID)",arvore.resumo+"  ·  FB = altura esquerda − altura direita")
        elif modo=="Min-Heap":
            vis=self.g.visualizar_heap();arvore=vis.arvore
            self._intro("Min-Heap indexada • prioridade, prazo, ID",arvore.resumo+"  ·  raiz = maior urgência")
            v=cartao(self.area,padx=10,pady=8);v.pack(fill="x",pady=(0,8))
            texto(v,"Vetor e índice auxiliar",peso="bold",tamanho=10).pack(anchor="w")
            campo=tk.Text(v,height=2,wrap="word",bg=t.BRANCO,fg=t.TEXTO,bd=0,font=(t.FONTE,9))
            barra=ttk.Scrollbar(v,orient="vertical",command=campo.yview)
            campo.configure(yscrollcommand=barra.set)
            barra.pack(side="right",fill="y",pady=(4,0))
            campo.pack(fill="x",expand=True,pady=(4,0))
            campo.insert("1.0","Vetor: "+str(list(vis.vetor))+"\nID → posição: "+", ".join(f"{i}→{p}" for i,p in vis.posicoes))
            campo.configure(state="disabled")
        else:
            arvore=self.g.visualizar_trie()
            self._intro("Trie • prefixos de títulos normalizados",arvore.resumo+"  ·  clique em um nó para ver os IDs.")
        d=Diagrama(self.area)
        self.detalhe=texto(self.area,"Clique em um nó para ver seus detalhes.",cor=t.MUTED,tamanho=10,wraplength=700,justify="left")
        self.detalhe.pack(side="bottom",fill="x",pady=(8,0))
        d.pack(fill="both",expand=True)
        desenhar_arvore(d,arvore,lambda no:self.detalhe.configure(text=" · ".join(no.linhas)+" — "+no.detalhes),binaria=modo!="Trie")

    def _intro(self,titulo,subtitulo):
        painel=cartao(self.area,padx=13,pady=10);painel.pack(fill="x",pady=(0,10))
        texto(painel,titulo,peso="bold",tamanho=13).pack(anchor="w")
        texto(painel,subtitulo,cor=t.MUTED,tamanho=9,wraplength=680,justify="left").pack(anchor="w",pady=(4,0))
        return painel

    def mostrar_grafo(self):
        vis=self.g.visualizar_grafo()
        self._intro("Grafo direcionado • pré-requisito → dependente",f"{len(vis.tarefas)} vértice(s) · {len(vis.arestas)} aresta(s) · Percurso DFS real a partir de um vértice.")
        barra=cartao(self.area,padx=12,pady=8);barra.pack(fill="x",pady=(0,9))
        self.opcoes_dfs={f"#{x.id}  {x.titulo}":x.id for x in vis.tarefas}
        valores=tuple(self.opcoes_dfs)
        if self.origem_dfs.get() not in valores:self.origem_dfs.set(valores[0] if valores else "")
        combo=ttk.Combobox(barra,textvariable=self.origem_dfs,values=valores,state="readonly",width=28)
        combo.pack(side="left",fill="x",expand=True,padx=(0,8))
        botao(barra,"Executar DFS",self.executar_dfs).pack(side="right")
        self.dfs_label=texto(self.area,"Selecione a origem e execute a busca.",cor=t.MUTED,tamanho=10,wraplength=680,justify="left")
        self.dfs_label.pack(fill="x",pady=(0,6))
        self.diagrama_dfs=Diagrama(self.area);self.diagrama_dfs.pack(fill="both",expand=True)
        desenhar_grafo(self.diagrama_dfs,vis)

    def executar_dfs(self):
        ident=self.opcoes_dfs.get(self.origem_dfs.get())
        if ident is None:self.app.feedback("Cadastre tarefas para executar a DFS.");return
        try:
            ordem=self.g.demonstrar_dfs(ident)
            self.dfs_label.configure(text="Ordem de visita: "+" → ".join(map(str,ordem)),fg=t.PRIMARIA_ESCURO)
            desenhar_grafo(self.diagrama_dfs,self.g.visualizar_grafo(),destaque=ordem)
        except Exception as e:self.app.erro(e)

    def mostrar_kmp(self):
        self._intro("Knuth-Morris-Pratt • pesquisa por conteúdo","Escolha uma tarefa real e um termo para acompanhar a LPS e as comparações.")
        barra=cartao(self.area,padx=10,pady=10);barra.pack(fill="x",pady=(0,9))
        barra.columnconfigure(0,weight=1)
        tarefas=self.g.listar()
        self.opcoes_kmp={f"#{x.id}  {x.titulo}":x.id for x in tarefas}
        valores=tuple(self.opcoes_kmp)
        if self.tarefa_kmp.get() not in valores:self.tarefa_kmp.set(valores[0] if valores else "")
        ttk.Combobox(barra,textvariable=self.tarefa_kmp,values=valores,state="readonly",width=20).grid(row=0,column=0,sticky="ew",padx=(0,8))
        ttk.Combobox(barra,textvariable=self.campo,values=("Título","Descrição"),state="readonly",width=13).grid(row=0,column=1,sticky="ew")
        texto(barra,"Termo",cor=t.MUTED,tamanho=9).grid(row=1,column=0,sticky="w",pady=(6,2))
        entrada=ttk.Entry(barra,textvariable=self.termo);entrada.grid(row=2,column=0,sticky="ew",padx=(0,8))
        entrada.bind("<Return>",lambda _:self.executar_kmp())
        botao(barra,"Pesquisar e demonstrar",self.executar_kmp).grid(row=2,column=1,sticky="ew")
        painel=cartao(self.area,padx=12,pady=10);painel.pack(fill="both",expand=True)
        lps_box=frame(painel,t.BRANCO);lps_box.pack(fill="x",pady=(0,8))
        self.lps_text=tk.Text(lps_box,height=4,wrap="char",bg="#F8FAFC",fg=t.TEXTO,font=("Consolas",11),relief="flat",padx=8,pady=6)
        barra_lps=ttk.Scrollbar(lps_box,orient="vertical",command=self.lps_text.yview)
        self.lps_text.configure(yscrollcommand=barra_lps.set,state="disabled")
        barra_lps.pack(side="right",fill="y")
        self.lps_text.pack(side="left",fill="x",expand=True)
        self.resultado=texto(painel,"Cadastre ou selecione uma tarefa para iniciar.",cor=t.MUTED,tamanho=10,wraplength=650,justify="left")
        self.resultado.pack(fill="x",pady=(0,7))
        self.passos=Tabela(painel,(("num","#",45,False),("i","Texto i",69,False),("j","Padrão j",84,False),("chars","Comparação",100,True),("acao","Ação",150,True),("prox","Próx. i,j",90,False)),altura=4)
        rodape=frame(painel,t.BRANCO);rodape.pack(side="bottom",fill="x",pady=(7,0))
        botao(rodape,"‹ Anterior",lambda:self.mover_passo(-1),"secundario").pack(side="left")
        botao(rodape,"Próximo ›",lambda:self.mover_passo(1),"secundario").pack(side="left",padx=6)
        self.passo_label=texto(rodape,"",cor=t.MUTED,tamanho=9,wraplength=330,justify="left")
        self.passo_label.pack(side="left",fill="x",expand=True)
        self.passos.pack(fill="both",expand=True)
        self.passos.tree.bind("<<TreeviewSelect>>",self.selecionar_passo)
        if valores:self.executar_kmp()

    def executar_kmp(self):
        ident=self.opcoes_kmp.get(self.tarefa_kmp.get())
        if ident is None:self.app.feedback("Nenhuma tarefa disponível.");return
        try:
            self.kmp=self.g.demonstrar_kmp(ident,"titulo" if self.campo.get()=="Título" else "descricao",self.termo.get())
        except Exception as e:self.app.erro(e);return
        v=self.kmp
        self.lps_text.configure(state="normal");self.lps_text.delete("1.0","end")
        self.lps_text.insert("end","Texto normalizado: "+v.texto+"\nPadrão: "+" ".join(v.padrao)+"\nLPS:    "+" ".join(map(str,v.lps)))
        self.lps_text.configure(state="disabled")
        self.resultado.configure(text=("Padrão encontrado" if v.encontrou else "Padrão não encontrado")+f" · {v.total} comparação(ões)"+(f" · exibindo as primeiras {len(v.passos)}" if v.total>len(v.passos) else "")+(" · termo vazio não filtra." if not v.padrao else ""),fg=t.VERDE if v.encontrou else t.VERMELHO)
        self.passos.preencher((n,(n+1,i,j,f"{v.texto[i]!r} × {v.padrao[j]!r}",acao,f"{ni}, {nj}"),"") for n,(i,j,ni,nj,acao) in enumerate(v.passos))
        self.passo=0
        self.mostrar_passo()

    def selecionar_passo(self,event=None):
        if self.kmp and self.passos.selecionado() is not None:
            self.passo=int(self.passos.selecionado())
            self.detalhe_passo()

    def mover_passo(self,delta):
        if self.kmp and self.kmp.passos:
            self.passo=min(len(self.kmp.passos)-1,max(0,self.passo+delta))
            self.mostrar_passo()

    def mostrar_passo(self):
        if self.kmp and self.kmp.passos:
            self.passos.tree.selection_set(str(self.passo));self.passos.tree.see(str(self.passo))
        self.detalhe_passo()

    def detalhe_passo(self):
        if not self.kmp or not self.kmp.passos:self.passo_label.configure(text="Nenhuma comparação.");return
        i,j,ni,nj,acao=self.kmp.passos[self.passo]
        self.passo_label.configure(text=f"Passo {self.passo+1}/{len(self.kmp.passos)} · {acao}   i: {i}→{ni}; j: {j}→{nj}")
