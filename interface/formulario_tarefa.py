"""Formulário modal para cadastro e edição, somente pela API do gerenciador."""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
from modelos.tarefa import Status
from . import tema as t
from .componentes import frame, texto, botao, Rolagem


class FormularioTarefa(tk.Toplevel):
    def __init__(self, app, tarefa=None):
        super().__init__(app.root)
        self.app, self.tarefa = app, tarefa
        self.title("Editar tarefa" if tarefa else "Nova tarefa")
        self.configure(bg=t.FUNDO)
        self.transient(app.root)
        self.minsize(480, 440)
        w, h = min(660, app.root.winfo_screenwidth()-60), min(760, app.root.winfo_screenheight()-90)
        x = max(0, app.root.winfo_rootx()+(app.root.winfo_width()-w)//2)
        y = max(0, app.root.winfo_rooty()+(app.root.winfo_height()-h)//2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        header = frame(self, t.BRANCO, padx=22, pady=16)
        header.pack(fill="x")
        texto(header, "Editar atividade" if tarefa else "Nova atividade", tamanho=19, peso="bold").pack(anchor="w")
        texto(header, "Preencha os dados e confirme para salvar.", cor=t.MUTED, tamanho=10).pack(anchor="w", pady=(4,0))
        acoes = frame(self, t.BRANCO, padx=20, pady=12)
        acoes.pack(side="bottom", fill="x")
        botao(acoes, "Salvar tarefa", self.salvar).pack(side="right")
        botao(acoes, "Cancelar", self.destroy, "secundario").pack(side="right", padx=(0,8))

        rolagem = Rolagem(self)
        rolagem.pack(fill="both", expand=True)
        form = frame(rolagem.interior, padx=22, pady=14)
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        self.vars = {}

        def campo(chave, rotulo, valor, linha, col=0, span=1, opcoes=None):
            bloco = frame(form)
            bloco.grid(row=linha, column=col, columnspan=span, sticky="ew", padx=(0, 8) if col==0 and span==1 else 0, pady=(0,12))
            texto(bloco, rotulo, peso="bold", tamanho=10).pack(anchor="w", pady=(0,4))
            var = tk.StringVar(value=valor)
            self.vars[chave] = var
            widget = ttk.Combobox(bloco, textvariable=var, values=opcoes, state="readonly") if opcoes else ttk.Entry(bloco, textvariable=var)
            widget.pack(fill="x")
            return widget

        primeiro = campo("titulo", "Título *", tarefa.titulo if tarefa else "", 0, span=2)
        campo("disciplina", "Disciplina *", tarefa.disciplina if tarefa else "", 1)
        campo("tipo", "Tipo * (ex.: prova, trabalho)", tarefa.tipo if tarefa else "", 1, col=1)
        campo("prazo", "Prazo * (DD/MM/AAAA)", (tarefa.prazo if tarefa else date.today()).strftime("%d/%m/%Y"), 2)
        campo("prioridade", "Prioridade", t.PRIORIDADES[tarefa.prioridade] if tarefa else "Média", 2, col=1, opcoes=tuple(t.PRIORIDADES.values()))
        campo("status", "Status", tarefa.status.value if tarefa else Status.PENDENTE.value, 3, span=2, opcoes=tuple(s.value for s in Status))
        bloco = frame(form)
        bloco.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0,12))
        texto(bloco, "Descrição", peso="bold", tamanho=10).pack(anchor="w", pady=(0,4))
        self.descricao = tk.Text(bloco, height=4, wrap="word", bg=t.BRANCO, fg=t.TEXTO, insertbackground=t.TEXTO,
                                 relief="flat", highlightthickness=1, highlightbackground=t.BORDA, font=(t.FONTE,10), padx=10, pady=8)
        self.descricao.pack(fill="x")
        if tarefa:
            self.descricao.insert("1.0", tarefa.descricao)
        dep = frame(form)
        dep.grid(row=5, column=0, columnspan=2, sticky="ew")
        texto(dep, "Pré-requisitos", peso="bold", tamanho=10).pack(anchor="w")
        texto(dep, "Clique em uma ou mais tarefas que precisam ser concluídas antes desta.", cor=t.MUTED, tamanho=9, wraplength=450, justify="left").pack(anchor="w", pady=(2,6))
        painel = frame(dep, t.BRANCO)
        painel.pack(fill="x")
        self.lista = tk.Listbox(painel, selectmode="multiple", exportselection=False, height=5,
                               bg=t.BRANCO, fg=t.TEXTO, selectbackground=t.PRIMARIA_ESCURO, selectforeground=t.BRANCO,
                               relief="flat", highlightthickness=1, highlightbackground=t.BORDA, font=(t.FONTE,10))
        barra = ttk.Scrollbar(painel, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.lista.pack(side="left", fill="both", expand=True)
        self.candidatas = [x for x in app.gerenciador.listar() if not tarefa or x.id != tarefa.id]
        atuais = app.gerenciador.dependencias(tarefa.id) if tarefa else []
        for i, x in enumerate(self.candidatas):
            self.lista.insert("end", f"#{x.id}  {x.titulo}  ·  {x.status.value}")
            if x.id in atuais:
                self.lista.selection_set(i)
        if not self.candidatas:
            texto(dep, "Nenhuma outra atividade cadastrada.", cor=t.MUTED, tamanho=9).pack(anchor="w", pady=(4,0))
        self.bind("<Escape>", lambda _: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grab_set()
        primeiro.focus_set()

    def salvar(self):
        try:
            try:
                prazo = datetime.strptime(self.vars["prazo"].get().strip(), "%d/%m/%Y").date()
            except ValueError:
                raise ValueError("Informe uma data válida no formato DD/MM/AAAA.") from None
            valor = {x: self.vars[x].get() for x in ("titulo","disciplina","tipo","status")}
            valor.update(prazo=prazo, descricao=self.descricao.get("1.0","end-1c"),
                         prioridade=next(i for i,n in t.PRIORIDADES.items() if n==self.vars["prioridade"].get()),
                         dependencias=[self.candidatas[i].id for i in self.lista.curselection()])
            if self.tarefa:
                self.app.gerenciador.editar(self.tarefa.id, **valor)
            else:
                self.app.gerenciador.criar(**valor)
        except Exception as erro:
            self.app.erro(erro, parent=self)
            return
        self.destroy()
        self.app.atualizar("Tarefa salva com sucesso.")
