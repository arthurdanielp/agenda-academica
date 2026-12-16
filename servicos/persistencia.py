"""Persistência de tarefas em JSON, com substituição atômica do arquivo."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from modelos.tarefa import Tarefa


class ErroPersistencia(Exception):
    """Arquivo legível, mas inválido/incompatível com o formato esperado."""


@dataclass(frozen=True, slots=True)
class DadosPersistidos:
    proximo_id: int
    tarefas: tuple[Tarefa, ...]
    arestas: tuple[tuple[int, int], ...]


def caminho_padrao() -> Path:
    """Diretório gravável do usuário, fora de eventual executável .exe."""
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) if local else Path.home() / ".local" / "share"
    return base / "GerenciadorAcademico" / "tarefas.json"


class PersistenciaJSON:
    VERSAO = 1

    def __init__(self, caminho: str | Path | None = None) -> None:
        self.caminho = Path(caminho) if caminho is not None else caminho_padrao()

    def carregar(self) -> DadosPersistidos | None:
        """Retorna None apenas se o arquivo não existir (primeiro uso)."""
        try:
            with self.caminho.open("r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
        except FileNotFoundError:
            return None
        except (ValueError, UnicodeError) as erro:
            raise ErroPersistencia("O arquivo JSON está inválido.") from erro

        try:
            if not isinstance(dados, dict) or type(dados.get("versao")) is not int:
                raise ValueError("Versão ausente ou inválida.")
            if dados["versao"] != self.VERSAO:
                raise ValueError("Versão do arquivo não suportada.")
            if type(dados["proximo_id"]) is not int or dados["proximo_id"] < 1:
                raise ValueError("Próximo ID inválido.")
            if not isinstance(dados["tarefas"], list) or not isinstance(dados["dependencias"], list):
                raise ValueError("Tarefas e dependências devem ser listas.")

            tarefas = []
            for registro in dados["tarefas"]:
                if not isinstance(registro, dict):
                    raise ValueError("Registro de tarefa inválido.")
                if set(registro) != {"id", "titulo", "descricao", "disciplina", "tipo", "prazo", "prioridade", "status"}:
                    raise ValueError("Campos de tarefa ausentes ou desconhecidos.")
                tarefas.append(Tarefa(**{**registro, "prazo": date.fromisoformat(registro["prazo"])}))

            arestas = []
            for par in dados["dependencias"]:
                if not isinstance(par, list) or len(par) != 2 or any(type(i) is not int or i < 1 for i in par):
                    raise ValueError("Relação de dependência inválida.")
                arestas.append((par[0], par[1]))

            return DadosPersistidos(dados["proximo_id"], tuple(tarefas), tuple(arestas))
        except (KeyError, TypeError, ValueError) as erro:
            raise ErroPersistencia(f"Dados inválidos no JSON: {erro}") from erro

    def salvar(self, dados: DadosPersistidos) -> None:
        """Grava o temporário, sincroniza e substitui o destino como último passo."""
        conteudo = {
            "versao": self.VERSAO,
            "proximo_id": dados.proximo_id,
            "tarefas": [
                {
                    "id": tarefa.id,
                    "titulo": tarefa.titulo,
                    "descricao": tarefa.descricao,
                    "disciplina": tarefa.disciplina,
                    "tipo": tarefa.tipo,
                    "prazo": tarefa.prazo.isoformat(),
                    "prioridade": tarefa.prioridade,
                    "status": tarefa.status.value,
                }
                for tarefa in dados.tarefas
            ],
            "dependencias": [list(par) for par in dados.arestas],
        }

        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.caminho.parent,
                prefix=f".{self.caminho.name}.",
                suffix=".tmp",
                delete=False,
            ) as arquivo:
                temporario = Path(arquivo.name)
                json.dump(conteudo, arquivo, ensure_ascii=False, indent=2)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            # O arquivo temporário está fechado (inclusive para Windows).
            # Nenhuma operação de I/O é feita depois da substituição bem-sucedida.
            os.replace(temporario, self.caminho)
        except BaseException:
            if temporario is not None:
                try:
                    temporario.unlink(missing_ok=True)
                except OSError:
                    # Não encobre o erro original; o JSON anterior permanece.
                    pass
            raise
