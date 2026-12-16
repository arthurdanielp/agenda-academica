from datetime import date
from tkinter import ttk
from interface import tema as t
from interface.componentes import frame, texto, botao, cartao, etiqueta, vazio, limpar, Rolagem
from .base import Tela


class Dashboard(Tela):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Visão geral","Acompanhe suas atividades e organize as próximas entregas.")
        botao(self.acoes,"+ Nova tarefa",app.nova_tarefa).pack(side="right")
        self.scroll=Rolagem(self.corpo)
        self.scroll.pack(fill="both",expand=True)
        self.atualizar()

    def atualizar(self):
        corpo=self.scroll.interior
        limpar(corpo)
        tarefas=self.g.listar()
        hoje=date.today()
        pendentes=sum(x.status.value=="pendente" for x in tarefas)
        andamento=sum(x.status.value=="em andamento" for x in tarefas)
        concluidas=sum(x.concluida for x in tarefas)
        ativos=[x for x in tarefas if not x.concluida]
        atrasadas=[x for x in ativos if x.prazo<hoje]
        cards=frame(corpo)
        cards.pack(fill="x",pady=(0,16))
        for i,(nome,num,cor,nota) in enumerate((
            ("Total de tarefas",len(tarefas),t.PRIMARIA_ESCURO,"Atividades cadastradas"),
            ("Pendentes",pendentes,t.AMARELO,"Aguardando início"),
            ("Em andamento",andamento,t.AZUL,"Em execução"),
            ("Concluídas",concluidas,t.VERDE,"Atividades finalizadas"),
        )):
            cards.columnconfigure(i,weight=1,uniform="metricas")
            card=cartao(cards,padx=14,pady=14)
            card.grid(row=0,column=i,sticky="nsew",padx=(0,10) if i<3 else 0)
            texto(card,nome,tamanho=10,cor=t.MUTED).pack(anchor="w")
            texto(card,str(num),tamanho=26,peso="bold",cor=cor).pack(anchor="w",pady=(5,2))
            texto(card,nota,tamanho=8,cor=t.MUTED,wraplength=120).pack(anchor="w")
        if not tarefas:
            card=vazio(corpo,"Vamos organizar seus estudos?","Seu painel começará a mostrar prazos, prioridades e progresso assim que você cadastrar a primeira atividade.")
            card.pack(fill="x",pady=(0,16))
            botao(card,"+ Cadastrar primeira tarefa",self.app.nova_tarefa).pack(anchor="w",pady=(14,0))
            return
        progresso=cartao(corpo,padx=18,pady=16)
        progresso.pack(fill="x",pady=(0,16))
        topo=frame(progresso,t.BRANCO)
        topo.pack(fill="x")
        texto(topo,"Progresso acadêmico",peso="bold",tamanho=14).pack(side="left")
        proporcao=100*concluidas/len(tarefas)
        texto(topo,f"{concluidas} de {len(tarefas)} concluídas • {proporcao:.0f}%",cor=t.MUTED,tamanho=10).pack(side="right")
        ttk.Progressbar(progresso,style="Agenda.Horizontal.TProgressbar",value=proporcao,maximum=100).pack(fill="x",pady=(12,0))
        if atrasadas:
            texto(progresso,f"{len(atrasadas)} tarefa(s) em atraso",cor=t.VERMELHO,tamanho=10,peso="bold").pack(anchor="w",pady=(8,0))
        urgente=self.g.mais_prioritaria()
        if urgente:
            u=cartao(corpo,padx=18,pady=13);u.pack(fill="x",pady=(0,16))
            texto(u,"Tarefa mais prioritária",tamanho=10,cor=t.MUTED).pack(anchor="w")
            linha=frame(u,t.BRANCO);linha.pack(fill="x",pady=(4,0))
            texto(linha,urgente.titulo,tamanho=14,peso="bold",wraplength=450,justify="left").pack(side="left",fill="x",expand=True)
            cor,fundo=t.CORES_PRIORIDADE[urgente.prioridade]
            etiqueta(linha,t.PRIORIDADES[urgente.prioridade],cor,fundo).pack(side="right")
            botao(u,"Ver atividade",lambda:self.app.editar_tarefa(urgente.id),"secundario").pack(anchor="w",pady=(8,0))
        lista=cartao(corpo,padx=18,pady=16)
        lista.pack(fill="x",pady=(0,10))
        topo=frame(lista,t.BRANCO);topo.pack(fill="x")
        texto(topo,"Próximas entregas",tamanho=14,peso="bold").pack(side="left")
        botao(topo,"Ver todas",lambda:self.app.navegar("Minhas tarefas"),"secundario").pack(side="right")
        if not ativos:
            texto(lista,"Todas as tarefas estão concluídas.",cor=t.VERDE).pack(anchor="w",pady=12)
        for x in ativos[:7]:
            linha=frame(lista,t.BRANCO,pady=9);linha.pack(fill="x")
            cor,fundo=t.CORES_PRIORIDADE[x.prioridade]
            frame(linha,cor,width=4).pack(side="left",fill="y",padx=(0,10))
            info=frame(linha,t.BRANCO);info.pack(side="left",fill="x",expand=True)
            texto(info,x.titulo,peso="bold",wraplength=420,justify="left").pack(anchor="w")
            texto(info,f"{x.disciplina}  ·  {x.prazo:%d/%m/%Y}"+("  •  Atrasada" if x.prazo<hoje else ""),cor=t.VERMELHO if x.prazo<hoje else t.MUTED,tamanho=9).pack(anchor="w")
            etiqueta(linha,t.PRIORIDADES[x.prioridade],cor,fundo).pack(side="right")
