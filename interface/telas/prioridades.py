from interface import tema as t
from interface.componentes import frame,texto,botao,cartao,etiqueta,Tabela,vazio,limpar
from .base import Tela


class Prioridades(Tela):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Prioridades","Ordenação por prioridade, prazo e ID. Tarefas concluídas ficam fora da fila.")
        botao(self.acoes,"+ Nova tarefa",app.nova_tarefa).pack(side="right")
        self.atualizar()

    def atualizar(self):
        limpar(self.corpo)
        raiz=self.g.mais_prioritaria()
        if not raiz:
            vazio(self.corpo,"Fila vazia","Nenhuma tarefa não concluída no momento.").pack(fill="x")
            return
        destaque=cartao(self.corpo,padx=18,pady=15);destaque.pack(fill="x",pady=(0,15))
        texto(destaque,"Tarefa mais prioritária — raiz da Min-Heap",cor=t.MUTED,tamanho=10).pack(anchor="w")
        linha=frame(destaque,t.BRANCO);linha.pack(fill="x",pady=(6,0))
        texto(linha,raiz.titulo,peso="bold",tamanho=18,wraplength=480,justify="left").pack(side="left",fill="x",expand=True)
        cor,fundo=t.CORES_PRIORIDADE[raiz.prioridade];etiqueta(linha,t.PRIORIDADES[raiz.prioridade],cor,fundo).pack(side="right")
        texto(destaque,f"{raiz.disciplina} · prazo {raiz.prazo:%d/%m/%Y}",cor=t.MUTED,tamanho=10).pack(anchor="w",pady=(4,8))
        botao(destaque,"Editar atividade",lambda:self.app.editar_tarefa(raiz.id)).pack(anchor="w")
        card=cartao(self.corpo,padx=12,pady=12);card.pack(fill="both",expand=True)
        texto(card,"Fila de atividades",peso="bold",tamanho=13).pack(anchor="w",pady=(0,8))
        self.tabela=Tabela(card,(("id","ID",55,False),("titulo","Título",260,True),("prior","Prioridade",90,False),("prazo","Prazo",110,False),("status","Status",120,False)))
        self.tabela.preencher((x.id,(x.id,x.titulo,t.PRIORIDADES[x.prioridade],x.prazo.strftime("%d/%m/%Y"),x.status.value),"") for x in self.g.listar_prioridades())
        self.tabela.tree.bind("<Double-1>",lambda _:self.editar())
        botao(card,"Editar selecionada",self.editar,"secundario").pack(side="bottom",anchor="e",pady=(8,0))
        self.tabela.pack(fill="both",expand=True)

    def editar(self):
        ident=self.tabela.selecionado()
        if ident:self.app.editar_tarefa(int(ident))
        else:self.app.feedback("Selecione uma atividade na fila.")
