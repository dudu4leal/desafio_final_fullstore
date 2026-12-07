"""CLI do verificador: imprime só o JSON dos pontos (spec 1, FR-06 e D3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ..aplicacao import casos_de_uso
from ..aplicacao.casos_de_uso import Caminhos
from ..dominio.erros import ErroAplicacao


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("uso: verificar.cmd <caminho da escala.json>", file=sys.stderr)
        return 2
    caminhos = Caminhos(Path(__file__).resolve().parents[2])
    try:
        escala = casos_de_uso.carregar_escala_da_loja(caminhos, Path(argv[1]))
        pontos = casos_de_uso.verificar_escala(caminhos, escala)
    except ErroAplicacao as erro:
        print(f"{erro.codigo}: {erro.detalhe}", file=sys.stderr)
        return 1
    # ensure_ascii=True: o console do Windows não corrompe a mensagem acentuada (D3).
    print(json.dumps([ponto.como_dict() for ponto in pontos], ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
