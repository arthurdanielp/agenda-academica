"""Modelo imutável de uma atividade acadêmica."""

from dataclasses import dataclass
from datetime import date
from enum import Enum

from estruturas.normalizacao import normalizar_texto


class Status(str, Enum):
    PENDENTE = "pendente"
    EM_ANDAMENTO = "em andamento"
    CONCLUIDA = "concluída"


@dataclass(frozen=True, slots=True)
class Tarefa:
    id: int
    titulo: str
    descricao: str
    disciplina: str
    tipo: str
    prazo: date
    prioridade: int = 2
    status: Status = Status.PENDENTE

    def __post_init__(self) -> None:
        if type(self.id) is not int or self.id < 1:
            raise ValueError("O ID deve ser um inteiro positivo.")

        for campo in ("titulo", "disciplina", "tipo"):
            valor = getattr(self, campo)
            if not isinstance(valor, str) or not normalizar_texto(valor).strip():
                raise ValueError(f"O campo {campo} é obrigatório.")
            object.__setattr__(self, campo, valor.strip())

        if not isinstance(self.descricao, str):
            raise TypeError("A descrição deve ser um texto.")
        if type(self.prazo) is not date:
            raise TypeError("O prazo deve ser do tipo datetime.date.")
        if type(self.prioridade) is not int or self.prioridade not in (1, 2, 3):
            raise ValueError("A prioridade deve ser 1 (alta), 2 (média) ou 3 (baixa).")
        object.__setattr__(self, "status", Status(self.status))

    @property
    def concluida(self) -> bool:
        return self.status is Status.CONCLUIDA
