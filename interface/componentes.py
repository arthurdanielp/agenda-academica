"""Componentes reutilizáveis: cartões, botões, tabelas e rolagem."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from . import tema as t


def frame(parent, bg=t.FUNDO, **kw):
    return tk.Frame(parent, bg=bg, **kw)


def texto(parent, valor="", *, tamanho=11, peso="normal", cor=t.TEXTO, bg=None, **kw):
    kw.setdefault("anchor", "w")
    return tk.Label(parent, text=valor, font=(t.FONTE, tamanho, peso), fg=cor,
                    bg=bg or parent.cget("bg"), **kw)


def botao(parent, valor, comando, tipo="principal", **kw):
    cores = {
        "principal": (t.PRIMARIA_ESCURO, t.BRANCO, t.PRIMARIA),
        "secundario": (t.BRANCO, t.TEXTO, "#E8EAF2"),
        "perigo": ("#FEE2E2", t.VERMELHO, "#FECACA"),
        "nav": (t.LATERAL, "#D5DFEE", t.LATERAL_ATIVO),
        "nav_ativo": (t.LATERAL_ATIVO, t.BRANCO, "#485773"),
    }
    bg, fg, hover = cores[tipo]
    b = tk.Button(parent, text=valor, command=comando, font=(t.FONTE, 10, "bold"),
                  bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                  relief="flat", bd=0, padx=13, pady=8, cursor="hand2",
                  highlightthickness=1, highlightbackground=bg, highlightcolor=t.PRIMARIA,
                  disabledforeground="#94A3B8", takefocus=True, **kw)
    b.bind("<Enter>", lambda _: b.configure(bg=hover) if str(b.cget("state")) != "disabled" else None)
    b.bind("<Leave>", lambda _: b.configure(bg=bg))
    return b


def cartao(parent, **kw):
    return frame(parent, t.BRANCO, highlightthickness=1, highlightbackground=t.BORDA, **kw)


def etiqueta(parent, valor, cor, fundo):
    return tk.Label(parent, text=valor, bg=fundo, fg=cor, font=(t.FONTE, 9, "bold"), padx=9, pady=4)


def limpar(parent):
    for w in parent.winfo_children():
        w.destroy()


def vazio(parent, titulo="Nada por aqui ainda", mensagem="Cadastre uma tarefa para começar."):
    f = cartao(parent, padx=20, pady=24)
    texto(f, titulo, tamanho=14, peso="bold").pack(anchor="w")
    texto(f, mensagem, tamanho=10, cor=t.MUTED, wraplength=500, justify="left").pack(anchor="w", pady=(6, 0))
    return f


class Rolagem(tk.Frame):
    def __init__(self, parent, bg=t.FUNDO):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, bd=0, highlightthickness=0)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.interior = frame(self.canvas, bg)
        self.janela = self.canvas.create_window(0, 0, anchor="nw", window=self.interior)
        self.interior.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.janela, width=e.width))
        for widget in (self.canvas, self.interior):
            widget.bind("<MouseWheel>", self._scroll)
            widget.bind("<Button-4>", lambda _: self.canvas.yview_scroll(-3, "units"))
            widget.bind("<Button-5>", lambda _: self.canvas.yview_scroll(3, "units"))

    def _scroll(self, e):
        self.canvas.yview_scroll(-max(-3, min(3, int(e.delta / 120) * 3)), "units")


class Tabela(tk.Frame):
    def __init__(self, parent, colunas, altura=12, selectmode="browse"):
        super().__init__(parent, bg=t.BRANCO)
        ids = tuple(c[0] for c in colunas)
        self.tree = ttk.Treeview(self, columns=ids, show="headings", height=altura,
                                 style="Agenda.Treeview", selectmode=selectmode)
        for col, rotulo, largura, stretch in colunas:
            self.tree.heading(col, text=rotulo)
            self.tree.column(col, width=largura, minwidth=min(largura, 60), stretch=stretch, anchor="w")
        v = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        h = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v.set, xscrollcommand=h.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        v.grid(row=0, column=1, sticky="ns")
        h.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree.tag_configure("par", background="#F8FAFC")
        self.tree.tag_configure("concluida", foreground=t.VERDE)
        self.tree.tag_configure("atrasada", foreground=t.VERMELHO)

    def preencher(self, linhas):
        selecao = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for n, (ident, valores, tag) in enumerate(linhas):
            tags = (("par",) if n % 2 else ()) + ((tag,) if tag else ())
            self.tree.insert("", "end", iid=str(ident), values=valores, tags=tags)
        if selecao and self.tree.exists(selecao[0]):
            self.tree.selection_set(selecao[0])

    def selecionado(self):
        ids = self.tree.selection()
        return ids[0] if ids else None


class Diagrama(tk.Frame):
    """Canvas com duas barras; os diagramas podem ser maiores que a janela."""
    def __init__(self, parent, altura=310):
        super().__init__(parent, bg=t.BRANCO, highlightthickness=1, highlightbackground=t.BORDA)
        self.canvas = tk.Canvas(self, bg=t.BRANCO, height=altura, bd=0, highlightthickness=0)
        v = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        h = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v.set, xscrollcommand=h.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v.grid(row=0, column=1, sticky="ns")
        h.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-int(e.delta/120)*3, "units"))
        self.canvas.bind("<Button-4>", lambda _: self.canvas.yview_scroll(-3, "units"))
        self.canvas.bind("<Button-5>", lambda _: self.canvas.yview_scroll(3, "units"))
        self.canvas.bind("<Configure>", lambda _: self._regiao())

    def limpar(self):
        self.canvas.delete("all")
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def finalizar(self):
        self.canvas.update_idletasks()
        self._regiao()

    def _regiao(self):
        caixa = self.canvas.bbox("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        self.canvas.configure(scrollregion=(0, 0, max(w, (caixa[2]+30) if caixa else w), max(h, (caixa[3]+30) if caixa else h)))

    def mensagem(self, mensagem):
        self.limpar()
        self.canvas.create_text(24, 34, text=mensagem, anchor="w", fill=t.MUTED, font=(t.FONTE, 11))
        self.finalizar()
