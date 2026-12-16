"""Paleta e estilo desktop da Agenda Acadêmica."""
import tkinter as tk
from tkinter import font, ttk

FUNDO = "#F5F7FB"
BRANCO = "#FFFFFF"
LATERAL = "#172233"
LATERAL_ATIVO = "#35435D"
PRIMARIA = "#6366F1"
PRIMARIA_ESCURO = "#4F46E5"
PRIMARIA_CLARA = "#EEF2FF"
TEXTO = "#243247"
MUTED = "#64748B"
BORDA = "#E2E8F0"
VERDE = "#087F5B"
AMARELO = "#A16207"
VERMELHO = "#B91C1C"
AZUL = "#2563EB"
FONTE = "Segoe UI"
PRIORIDADES = {1: "Alta", 2: "Média", 3: "Baixa"}
CORES_PRIORIDADE = {1: (VERMELHO, "#FEE2E2"), 2: (AMARELO, "#FEF3C7"), 3: (VERDE, "#D1FAE5")}
CORES_STATUS = {
    "pendente": (AMARELO, "#FEF3C7"),
    "em andamento": (AZUL, "#DBEAFE"),
    "concluída": (VERDE, "#D1FAE5"),
}


def configurar(root):
    global FONTE
    familias = font.families(root)
    FONTE = "Segoe UI" if "Segoe UI" in familias else "DejaVu Sans" if "DejaVu Sans" in familias else "TkDefaultFont"
    root.option_add("*Font", (FONTE, 10))
    root.configure(bg=FUNDO)
    estilo = ttk.Style(root)
    estilo.configure("Agenda.Treeview", rowheight=38, font=(FONTE, 10), background=BRANCO, fieldbackground=BRANCO, foreground=TEXTO)
    estilo.configure("Agenda.Treeview.Heading", font=(FONTE, 10, "bold"), padding=(8, 10), foreground=MUTED)
    estilo.map("Agenda.Treeview", background=[("selected", PRIMARIA_ESCURO)], foreground=[("selected", BRANCO)])
    estilo.configure("Agenda.Horizontal.TProgressbar", background=PRIMARIA, troughcolor=BORDA)
    estilo.configure("TCombobox", padding=5)
    estilo.configure("TEntry", padding=6)
