"""Entrada do aplicativo desktop. Execute python main.py."""
import argparse
import sys
from tkinter import messagebox

import ttkbootstrap as tb
from servicos.gerenciador import GerenciadorTarefas
from interface.janela_principal import Aplicativo


def main():
    parser = argparse.ArgumentParser(description="Agenda Acadêmica")
    parser.add_argument("--dados", help="Caminho opcional para um JSON de teste")
    args = parser.parse_args()
    root = tb.Window(themename="litera")
    root.withdraw()
    try:
        gerenciador = GerenciadorTarefas(args.dados)
    except Exception as erro:
        messagebox.showerror("Não foi possível abrir a Agenda Acadêmica",
                             f"Os dados não foram alterados.\n\n{erro}", parent=root)
        root.destroy()
        return 1
    app = Aplicativo(gerenciador, root)
    root.deiconify()
    app.executar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
