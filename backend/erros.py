"""Erro esperado da aplicação e o catálogo de códigos estáveis (NFR-04).

Quem consome compara com o código, nunca com o texto da mensagem: o texto pode
melhorar, o código não muda.
"""

from __future__ import annotations


class CodigoErro:
    """Todos os códigos de erro que o sistema emite, num lugar só."""

    ARQUIVO_AUSENTE = "ARQUIVO_AUSENTE"
    CABECALHO_INVALIDO = "CABECALHO_INVALIDO"
    DATA_INVALIDA = "DATA_INVALIDA"
    CARGA_INVALIDA = "CARGA_INVALIDA"
    COLABORADOR_INVALIDO = "COLABORADOR_INVALIDO"
    FERIAS_INVALIDA = "FERIAS_INVALIDA"
    FERIADO_INVALIDO = "FERIADO_INVALIDO"
    PREFERENCIA_INVALIDA = "PREFERENCIA_INVALIDA"
    COLABORADOR_NAO_ENCONTRADO = "COLABORADOR_NAO_ENCONTRADO"
    SOLVER_SEM_SOLUCAO = "SOLVER_SEM_SOLUCAO"
    COBERTURA_INVALIDA = "COBERTURA_INVALIDA"
    LOJA_SEM_COBERTURA = "LOJA_SEM_COBERTURA"
    LOJA_DESCONHECIDA = "LOJA_DESCONHECIDA"
    LOJA_AMBIGUA = "LOJA_AMBIGUA"
    ESCALA_NAO_ENCONTRADA = "ESCALA_NAO_ENCONTRADA"
    ESCALA_INVALIDA = "ESCALA_INVALIDA"
    JSON_INVALIDO = "JSON_INVALIDO"
    PEDIDO_INVALIDO = "PEDIDO_INVALIDO"
    CAMPO_OBRIGATORIO = "CAMPO_OBRIGATORIO"
    ID_REPETIDO = "ID_REPETIDO"
    ROTA_DESCONHECIDA = "ROTA_DESCONHECIDA"
    ERRO_INTERNO = "ERRO_INTERNO"


class ErroAplicacao(Exception):
    """Erro com código estável e status HTTP sugerido.

    Quem trata é a borda (API ou CLI). No meio do caminho, ninguém captura `Exception`
    para engolir: o erro sobe com o código intacto.
    """

    def __init__(self, codigo: str, detalhe: str, status: int = 422) -> None:
        super().__init__(f"{codigo}: {detalhe}")
        self.codigo = codigo
        self.detalhe = detalhe
        self.status = status
