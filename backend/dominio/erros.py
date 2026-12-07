"""Erro único da aplicação, com código estável e mensagem útil (NFR-04)."""

from __future__ import annotations


class ErroAplicacao(Exception):
    """Erro esperado, com código estável para o cliente.

    Quem captura é a borda (API ou CLI), que traduz para `{ "error": { "code", "detail" } }`
    ou para o stderr. Nunca é engolido por `except` genérico no meio do caminho.
    """

    def __init__(self, codigo: str, detalhe: str, status: int = 422) -> None:
        super().__init__(f"{codigo}: {detalhe}")
        self.codigo = codigo
        self.detalhe = detalhe
        self.status = status
