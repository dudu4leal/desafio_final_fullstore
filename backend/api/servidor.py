"""Servidor HTTP local: API e arquivos do front.

Só escuta em 127.0.0.1 e usa apenas a biblioteca padrão. Não tem regra de negócio:
cada rota é uma chamada ao serviço.
"""

from __future__ import annotations

import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .. import dados as arquivos
from ..dominio.modelo import Colaborador
from ..erros import CodigoErro, ErroAplicacao
from ..servico import (
    Caminhos,
    alterar_colaborador,
    cadastrar_colaborador,
    carregar_escala_da_loja,
    contexto,
    listar_colaboradores,
    salvar_escala_da_loja,
    sugerir_escala,
    verificar_escala,
)

TIPOS_ESTATICOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def _json(payload: dict | list) -> tuple[bytes, str]:
    return (
        json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        "application/json; charset=utf-8",
    )


def colaborador_para_dict(colaborador: Colaborador) -> dict:
    return {
        "id": colaborador.id,
        "nome": colaborador.nome,
        "loja_id": colaborador.loja_id,
        "cargo": colaborador.cargo,
        "data_admissao": colaborador.admissao.isoformat(),
        "data_desligamento": (
            colaborador.desligamento.isoformat() if colaborador.desligamento else None
        ),
        "dias_trabalho_semana": colaborador.dias_trabalho_semana,
    }


def criar_handler(caminhos: Caminhos) -> type[BaseHTTPRequestHandler]:
    """Cria o handler com os caminhos amarrados, sem estado global mutável."""

    class Handler(BaseHTTPRequestHandler):
        server_version = "EscalaAurora/1.0"

        # ------------------------------------------------------------- infraestrutura

        def do_GET(self) -> None:
            self._tratar("GET")

        def do_POST(self) -> None:
            self._tratar("POST")

        def do_PUT(self) -> None:
            self._tratar("PUT")

        def _tratar(self, metodo: str) -> None:
            rota = urlparse(self.path).path
            try:
                status, corpo, tipo = self._despachar(metodo, rota)
            except ErroAplicacao as erro:
                self._responder(*self._erro(erro.status, erro.codigo, erro.detalhe))
                return
            except Exception as erro:  # fronteira: vira 500 com código estável, nunca silêncio
                traceback.print_exc(file=sys.stderr)
                self._responder(*self._erro(500, CodigoErro.ERRO_INTERNO, str(erro)))
                return
            self._responder(status, corpo, tipo)

        def _erro(self, status: int, codigo: str, detalhe: str) -> tuple[int, bytes, str]:
            corpo, tipo = _json({"error": {"code": codigo, "detail": detalhe}})
            return status, corpo, tipo

        def _responder(self, status: int, corpo: bytes, tipo: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _ler_json(self) -> dict:
            tamanho = int(self.headers.get("Content-Length") or 0)
            bruto = self.rfile.read(tamanho) if tamanho else b""
            if not bruto:
                return {}
            try:
                return json.loads(bruto.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as erro:
                raise ErroAplicacao(
                    CodigoErro.JSON_INVALIDO, f"o corpo não é JSON válido: {erro}", status=400
                ) from None

        # ------------------------------------------------------------------- rotas

        def _despachar(self, metodo: str, rota: str) -> tuple[int, bytes, str]:
            rotas = {
                ("GET", "/api/contexto"): self._get_contexto,
                ("GET", "/api/colaboradores"): self._get_colaboradores,
                ("GET", "/api/escala"): self._get_escala,
                ("POST", "/api/colaboradores"): self._post_colaborador,
                ("POST", "/api/escala"): self._post_escala,
                ("POST", "/api/escala/verificar"): self._post_verificar,
                ("POST", "/api/escala/sugerir"): self._post_sugerir,
            }
            acao = rotas.get((metodo, rota))
            if acao is not None:
                return acao()
            if metodo == "PUT" and rota.startswith("/api/colaboradores/"):
                return self._put_colaborador(rota.rsplit("/", 1)[-1])
            if metodo == "GET" and rota == "/painel":
                return self._estatico("/painel.html")
            if metodo == "GET" and not rota.startswith("/api/"):
                return self._estatico(rota)
            raise ErroAplicacao(
                CodigoErro.ROTA_DESCONHECIDA,
                f"não existe a rota {metodo} {rota}",
                status=404,
            )

        def _get_contexto(self) -> tuple[int, bytes, str]:
            return (200, *_json({"data": contexto(caminhos)}))

        def _get_colaboradores(self) -> tuple[int, bytes, str]:
            colaboradores = listar_colaboradores(caminhos)
            return (200, *_json({"data": [colaborador_para_dict(c) for c in colaboradores]}))

        def _get_escala(self) -> tuple[int, bytes, str]:
            escala = carregar_escala_da_loja(caminhos)
            return (200, *_json({"data": arquivos.escala_para_dict(escala)}))

        def _post_colaborador(self) -> tuple[int, bytes, str]:
            criado = cadastrar_colaborador(caminhos, self._ler_json())
            return (201, *_json({"data": colaborador_para_dict(criado)}))

        def _post_escala(self) -> tuple[int, bytes, str]:
            escala = arquivos.escala_de_dict(self._ler_json(), "corpo do pedido")
            salvar_escala_da_loja(caminhos, escala)
            return (200, *_json({"data": arquivos.escala_para_dict(escala)}))

        def _post_sugerir(self) -> tuple[int, bytes, str]:
            escala = sugerir_escala(caminhos)
            return (200, *_json({"data": arquivos.escala_para_dict(escala)}))

        def _put_colaborador(self, colaborador_id: str) -> tuple[int, bytes, str]:
            alterado = alterar_colaborador(caminhos, colaborador_id, self._ler_json())
            return (200, *_json({"data": colaborador_para_dict(alterado)}))

        def _post_verificar(self) -> tuple[int, bytes, str]:
            escala = arquivos.escala_de_dict(self._ler_json(), "corpo do pedido")
            pontos = verificar_escala(caminhos, escala)
            return (200, *_json({"data": [ponto.como_dict() for ponto in pontos]}))

        def _estatico(self, rota: str) -> tuple[int, bytes, str]:
            relativo = "index.html" if rota in ("", "/") else rota.lstrip("/")
            arquivo = (caminhos.frontend / relativo).resolve()
            if caminhos.frontend.resolve() not in arquivo.parents or not arquivo.is_file():
                raise ErroAplicacao(
                    CodigoErro.ROTA_DESCONHECIDA, f"não existe {rota}", status=404
                )
            tipo = TIPOS_ESTATICOS.get(arquivo.suffix, "application/octet-stream")
            return 200, arquivo.read_bytes(), tipo

    return Handler


def criar_servidor(
    caminhos: Caminhos, porta: int = 8000, host: str = "127.0.0.1"
) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, porta), criar_handler(caminhos))


def main(argv: list[str]) -> int:
    try:
        porta = int(argv[1]) if len(argv) > 1 else 8000
    except ValueError:
        print("uso: python -m backend.api.servidor [porta]", file=sys.stderr)
        return 2
    caminhos = Caminhos(Path(__file__).resolve().parents[2])
    servidor = criar_servidor(caminhos, porta=porta)
    host, porta_real = servidor.server_address[0], servidor.server_address[1]
    print(f"Escala da Rede Aurora em http://{host}:{porta_real}/", file=sys.stderr)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
