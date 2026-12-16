import tkinter as tk
from interface import tema as t
from interface.componentes import frame, texto


class Tela(tk.Frame):
    def __init__(self, parent, app, titulo, subtitulo):
        super().__init__(parent, bg=t.FUNDO)
        self.app = app
        self.g = app.gerenciador
        self.cabecalho = frame(self)
        self.cabecalho.pack(fill="x", pady=(0, 20))
        self.cabecalho.columnconfigure(0, weight=1)
        titulos = frame(self.cabecalho)
        titulos.grid(row=0, column=0, sticky="ew")
        texto(titulos, titulo, tamanho=23, peso="bold").pack(anchor="w")
        texto(titulos, subtitulo, tamanho=10, cor=t.MUTED, wraplength=620, justify="left").pack(anchor="w", pady=(3, 0))
        self.acoes = frame(self.cabecalho)
        self.acoes.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.corpo = frame(self)
        self.corpo.pack(fill="both", expand=True)

    def atualizar(self):
        raise NotImplementedError
