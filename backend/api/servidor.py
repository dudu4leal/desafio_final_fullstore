"""Servidor HTTP local com a API e os arquivos do front (spec 1, T5 e D2).

Só escuta em 127.0.0.1 (NFR-03) e usa apenas a biblioteca padrão (NFR-01).
"""

from __future__ import annotations

import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from ..aplicacao import casos_de_uso
from ..aplicacao.casos_de_uso import Caminhos
from ..dominio.erros import ErroAplicacao
from ..dominio.modelo import Colaborador
from ..infra.escala_json import escala_para_dict

TIPOS: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def _json(payload: dict | list) -> tuple[bytes, str]:
    return (
        json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        "application/json; charset=utf-8",
    )


def _colaborador_dict(colaborador: Colaborador) -> dict:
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
    """Cria o handler com os caminhos amarrados; evita estado global mutável."""

    class Handler(BaseHTTPRequestHandler):
        server_version = "EscalaAurora/1.0"

        def do_GET(self) -> None:
            self._tratar(self._get)

        def do_POST(self) -> None:
            self._tratar(self._post)

        def _tratar(self, acao) -> None:
            try:
                status, corpo, tipo = acao()
            except ErroAplicacao as erro:
                self._erro(erro.status, erro.codigo, erro.detalhe)
                return
            except Exception as erro:  # fronteira: vira 500 com código estável, nunca silêncio
                traceback.print_exc(file=sys.stderr)
                self._erro(500, "ERRO_INTERNO", str(erro))
                return
            self._responder(status, corpo, tipo)

        def _erro(self, status: int, codigo: str, detalhe: str) -> None:
            corpo, tipo = _json({"error": {"code": codigo, "detail": detalhe}})
            self._responder(status, corpo, tipo)

        def _responder(self, status: int, corpo: bytes, tipo: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _get(self) -> tuple[int, bytes, str]:
            rota = urlparse(self.path).path
            return self._get_api(rota) if rota.startswith("/api/") else self._get_estatico(rota)

        def _get_api(self, rota: str) -> tuple[int, bytes, str]:
            if rota == "/api/contexto":
                return (200, *_json({"data": casos_de_uso.loja_e_periodo(caminhos)}))
            if rota == "/api/colaboradores":
                colaboradores = casos_de_uso.listar_colaboradores(caminhos)
                return (200, *_json({"data": [_colaborador_dict(c) for c in colaboradores]}))
            if rota == "/api/escala":
                escala = casos_de_uso.carregar_escala_da_loja(caminhos)
                return (200, *_json({"data": escala_para_dict(escala)}))
            raise ErroAplicacao("ROTA_DESCONHECIDA", f"não existe a rota {rota}", status=404)

        def _get_estatico(self, rota: str) -> tuple[int, bytes, str]:
            relativo = "index.html" if rota in ("", "/") else rota.lstrip("/")
            arquivo = (caminhos.frontend / relativo).resolve()
            if caminhos.frontend.resolve() not in arquivo.parents or not arquivo.is_file():
                raise ErroAplicacao("ROTA_DESCONHECIDA", f"não existe {rota}", status=404)
            tipo = TIPOS.get(arquivo.suffix, "application/octet-stream")
            return 200, arquivo.read_bytes(), tipo

        def _post(self) -> tuple[int, bytes, str]:
            rota = urlparse(self.path).path
            if rota == "/api/colaboradores":
                criado = casos_de_uso.cadastrar_colaborador(caminhos, self._ler_json())
                return (201, *_json({"data": _colaborador_dict(criado)}))
            if rota == "/api/escala":
                escala = casos_de_uso.escala_do_pedido(caminhos, self._ler_json())
                casos_de_uso.salvar_escala_da_loja(caminhos, escala)
                return (200, *_json({"data": escala_para_dict(escala)}))
            if rota == "/api/escala/verificar":
                escala = casos_de_uso.escala_do_pedido(caminhos, self._ler_json())
                pontos = casos_de_uso.verificar_escala(caminhos, escala)
                return (200, *_json({"data": [ponto.como_dict() for ponto in pontos]}))
            raise ErroAplicacao("ROTA_DESCONHECIDA", f"não existe a rota {rota}", status=404)

        def _ler_json(self) -> dict:
            tamanho = int(self.headers.get("Content-Length") or 0)
            bruto = self.rfile.read(tamanho) if tamanho else b""
            if not bruto:
                return {}
            try:
                return json.loads(bruto.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as erro:
                raise ErroAplicacao(
                    "JSON_INVALIDO", f"o corpo não é JSON válido: {erro}", status=400
                ) from None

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
