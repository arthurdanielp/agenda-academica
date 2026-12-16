import calendar
from datetime import date
from interface import tema as t
from interface.componentes import frame,texto,botao,cartao,etiqueta,limpar,Rolagem
from .base import Tela

MESES=("Janeiro","Fevereiro","Março","Abril","Maio","Junho","Julho","Agosto","Setembro","Outubro","Novembro","Dezembro")


class Calendario(Tela):
    def __init__(self,parent,app):
        super().__init__(parent,app,"Calendário","Consulte seus prazos por mês e selecione um dia.")
        botao(self.acoes,"+ Nova tarefa",app.nova_tarefa).pack(side="right")
        self.selecionado=date.today()
        self.ano,self.mes=self.selecionado.year,self.selecionado.month
        self.scroll=Rolagem(self.corpo);self.scroll.pack(fill="both",expand=True)
        self.atualizar()

    def mudar_mes(self,delta):
        mes=self.mes+delta
        ano=self.ano
        if mes<1:mes=12;ano-=1
        elif mes>12:mes=1;ano+=1
        if 1<=ano<=9999:
            self.ano,self.mes=ano,mes;self.selecionado=date(ano,mes,1);self.atualizar()

    def hoje(self):
        self.selecionado=date.today();self.ano,self.mes=self.selecionado.year,self.selecionado.month;self.atualizar()

    def selecionar(self,dia):
        self.selecionado=date(self.ano,self.mes,dia);self.atualizar()

    def atualizar(self):
        corpo=self.scroll.interior;limpar(corpo)
        painel=cartao(corpo,padx=15,pady=12);painel.pack(fill="x",pady=(0,15))
        topo=frame(painel,t.BRANCO);topo.pack(fill="x",pady=(0,10))
        botao(topo,"‹",lambda:self.mudar_mes(-1),"secundario").pack(side="left")
        botao(topo,"›",lambda:self.mudar_mes(1),"secundario").pack(side="left",padx=(5,10))
        texto(topo,f"{MESES[self.mes-1]} de {self.ano}",tamanho=16,peso="bold").pack(side="left")
        botao(topo,"Hoje",self.hoje,"secundario").pack(side="right")
        fim=calendar.monthrange(self.ano,self.mes)[1]
        tarefas=self.g.buscar_intervalo(date(self.ano,self.mes,1),date(self.ano,self.mes,fim))
        dias={}
        for x in tarefas:dias.setdefault(x.prazo.day,[]).append(x)
        grade=frame(painel,t.BRANCO);grade.pack(fill="x")
        for i,nome in enumerate(("Seg","Ter","Qua","Qui","Sex","Sáb","Dom")):
            grade.columnconfigure(i,weight=1,uniform="dia")
            texto(grade,nome,cor=t.MUTED,tamanho=9,peso="bold",anchor="center").grid(row=0,column=i,sticky="ew",pady=(0,5))
        for r,semana in enumerate(calendar.Calendar().monthdayscalendar(self.ano,self.mes),1):
            for i,dia in enumerate(semana):
                if not dia:
                    frame(grade,"#F8FAFC",height=47).grid(row=r,column=i,sticky="nsew",padx=2,pady=2);continue
                ativos=sum(not x.concluida for x in dias.get(dia,()))
                total=len(dias.get(dia,()))
                sel=self.selecionado==date(self.ano,self.mes,dia)
                valor=str(dia)+(f"\n{total} tarefa(s)" if total else "\n ")
                b=botao(grade,valor,lambda dia=dia:self.selecionar(dia),"principal" if sel else "secundario",width=3)
                b.configure(pady=5,font=(t.FONTE,9,"bold" if total or sel else "normal"))
                if not sel and total:
                    b.configure(fg=t.PRIMARIA_ESCURO if ativos else t.VERDE,highlightbackground="#C7D2FE")
                b.grid(row=r,column=i,sticky="nsew",padx=2,pady=2)
        card=cartao(corpo,padx=18,pady=15);card.pack(fill="x")
        texto(card,f"Atividades de {self.selecionado:%d/%m/%Y}",peso="bold",tamanho=14).pack(anchor="w")
        do_dia=self.g.buscar_intervalo(self.selecionado,self.selecionado)
        if not do_dia:texto(card,"Nenhuma entrega neste dia.",cor=t.MUTED).pack(anchor="w",pady=(12,0))
        for x in do_dia:
            linha=frame(card,t.BRANCO,pady=7);linha.pack(fill="x")
            texto(linha,x.titulo,peso="bold",wraplength=360,justify="left").pack(side="left",fill="x",expand=True)
            cor,fundo=t.CORES_STATUS[x.status.value];etiqueta(linha,x.status.value,cor,fundo).pack(side="left",padx=7)
            botao(linha,"Editar",lambda ident=x.id:self.app.editar_tarefa(ident),"secundario").pack(side="right")
