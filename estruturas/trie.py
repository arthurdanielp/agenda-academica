"""Trie de títulos normalizados, com listas de filhos e múltiplos IDs."""

from __future__ import annotations

from .normalizacao import normalizar_texto


class _No:
    __slots__ = ("caractere", "filhos", "ids")

    def __init__(self, caractere: str = "") -> None:
        self.caractere = caractere
        self.filhos: list[_No] = []
        # Só os nós terminais precisam guardar uma lista de IDs.
        self.ids: list[int] | None = None

    def buscar_filho(self, caractere: str) -> _No | None:
        """Procura o próximo caractere sequencialmente entre os filhos."""
        for filho in self.filhos:
            if filho.caractere == caractere:
                return filho
        return None


class Trie:
    """Índice de títulos (não de objetos Tarefa).

    Cada combinação de título normalizado e ID pode aparecer uma vez.
    Cabe ao gerenciador central manter um único título atual por ID.
    """

    def __init__(self) -> None:
        self._raiz = _No()
        self._tamanho = 0

    def __len__(self) -> int:
        """Quantidade de associações entre títulos e IDs."""
        return self._tamanho

    @staticmethod
    def _validar_id(id_tarefa: int) -> None:
        if type(id_tarefa) is not int:
            raise TypeError("O ID deve ser um inteiro.")

    @staticmethod
    def _validar_titulo(titulo: str) -> str:
        normalizado = normalizar_texto(titulo)
        if not normalizado.strip():
            raise ValueError("O título não pode ser vazio.")
        return normalizado

    def _localizar(self, texto_normalizado: str) -> _No | None:
        no = self._raiz
        for caractere in texto_normalizado:
            filho = no.buscar_filho(caractere)
            if filho is None:
                return None
            no = filho
        return no

    def inserir(self, titulo: str, id_tarefa: int) -> None:
        """Indexa um título; rejeita associação repetida."""
        self._validar_id(id_tarefa)
        texto = self._validar_titulo(titulo)

        no = self._raiz
        for caractere in texto:
            filho = no.buscar_filho(caractere)
            if filho is None:
                filho = _No(caractere)
                no.filhos.append(filho)
            no = filho

        if no.ids is None:
            no.ids = []
        elif id_tarefa in no.ids:
            raise ValueError("Este ID já está indexado com esse título.")

        no.ids.append(id_tarefa)
        self._tamanho += 1

    def buscar_titulo(self, titulo: str) -> list[int]:
        """Retorna os IDs associados exatamente ao título normalizado."""
        no = self._localizar(self._validar_titulo(titulo))
        if no is None or no.ids is None:
            return []
        return sorted(no.ids)

    def buscar_prefixo(self, prefixo: str) -> list[int]:
        """Retorna IDs em ordem crescente; prefixo vazio retorna todos."""
        no = self._localizar(normalizar_texto(prefixo))
        if no is None:
            return []

        resultado: list[int] = []
        pilha = [no]
        # Percorre somente a subárvore correspondente ao prefixo.
        while pilha:
            atual = pilha.pop()
            if atual.ids is not None:
                resultado.extend(atual.ids)
            pilha.extend(atual.filhos)

        return sorted(resultado)

    def remover(self, titulo: str, id_tarefa: int) -> None:
        """Remove somente a associação indicada e poda os ramos vazios."""
        self._validar_id(id_tarefa)
        texto = self._validar_titulo(titulo)
        no = self._raiz
        caminho: list[tuple[_No, _No]] = []

        for caractere in texto:
            filho = no.buscar_filho(caractere)
            if filho is None:
                raise KeyError((texto, id_tarefa))
            caminho.append((no, filho))
            no = filho

        if no.ids is None:
            raise KeyError((texto, id_tarefa))
        try:
            no.ids.remove(id_tarefa)
        except ValueError:
            raise KeyError((texto, id_tarefa)) from None

        self._tamanho -= 1
        if not no.ids:
            no.ids = None

        # Um nó com outros IDs ou filhos ainda pertence a algum título.
        for pai, filho in reversed(caminho):
            if filho.ids is not None or filho.filhos:
                break
            pai.filhos.remove(filho)
