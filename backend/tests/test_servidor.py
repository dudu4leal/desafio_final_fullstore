"""O servidor HTTP de ponta a ponta, sem navegador (FR-001 a FR-009, E9 a E11)."""

from __future__ import annotations

import http.client
import json
import threading
import unittest

from backend.api.servidor import criar_servidor
from backend.servico import Caminhos
from backend.tests.apoio import repositorio_temporario


class Servidor(unittest.TestCase):
    """Um servidor por teste, em porta efêmera, sobre uma cópia limpa de ``dados/``."""

    def setUp(self):
        self.caminhos = Caminhos(repositorio_temporario(com_frontend=True))
        self.servidor = criar_servidor(self.caminhos, porta=0)
        # O log de requisição não interessa ao teste e polui a saída da suíte.
        self.servidor.RequestHandlerClass.log_message = lambda *args, **kwargs: None
        self.porta = self.servidor.server_address[1]
        self.thread = threading.Thread(
            target=lambda: self.servidor.serve_forever(poll_interval=0.02),
            daemon=True,
        )
        self.thread.start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.thread.join(timeout=15)

    def pedir(self, metodo: str, rota: str, corpo: object | None = None):
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=15)
        try:
            cabecalhos = {"Content-Type": "application/json"} if corpo is not None else {}
            dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
            conexao.request(metodo, rota, body=dados, headers=cabecalhos)
            resposta = conexao.getresponse()
            return resposta.status, resposta.read(), resposta.getheader("Content-Type") or ""
        finally:
            conexao.close()

    def pedir_bruto(self, metodo: str, rota: str, corpo: bytes):
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=15)
        try:
            conexao.request(metodo, rota, body=corpo, headers={"Content-Type": "application/json"})
            resposta = conexao.getresponse()
            return resposta.status, resposta.read()
        finally:
            conexao.close()

    @staticmethod
    def json_de(bruto: bytes) -> dict:
        return json.loads(bruto.decode("utf-8"))


class RotasDeLeitura(Servidor):
    def test_colaboradores_devolve_o_quadro(self):
        status, bruto, tipo = self.pedir("GET", "/api/colaboradores")
        self.assertEqual(status, 200)
        self.assertIn("application/json", tipo)
        dados = self.json_de(bruto)["data"]
        self.assertEqual(len(dados), 11)
        self.assertNotIn("C0030", [c["id"] for c in dados])
        self.assertEqual([c["id"] for c in dados], sorted(c["id"] for c in dados))

    def test_contexto_traz_loja_periodo_e_cobertura(self):
        status, bruto, _ = self.pedir("GET", "/api/contexto")
        self.assertEqual(status, 200)
        dados = self.json_de(bruto)["data"]
        self.assertEqual(dados["loja"], {"id": "L004", "nome": "Aurora Shopping Centro"})
        self.assertEqual(dados["periodo"], {"inicio": "2027-03-01", "fim": "2027-03-28"})
        self.assertEqual(
            sorted(dados["cobertura"]), ["dom", "qua", "qui", "sab", "seg", "sex", "ter"]
        )

    def test_escala_ausente_devolve_404_com_codigo(self):
        status, bruto, _ = self.pedir("GET", "/api/escala")
        self.assertEqual(status, 404)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "ESCALA_NAO_ENCONTRADA")

    def test_rota_desconhecida_devolve_404(self):
        status, bruto, _ = self.pedir("GET", "/api/nao_existe")
        self.assertEqual(status, 404)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "ROTA_DESCONHECIDA")


class Escrita(Servidor):
    def test_cadastra_colaborador(self):
        status, bruto, _ = self.pedir(
            "POST",
            "/api/colaboradores",
            {
                "id": "C0099",
                "nome": "Nova Pessoa",
                "cargo": "vendedor",
                "data_admissao": "2027-03-01",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(self.json_de(bruto)["data"]["id"], "C0099")

        _, bruto, _ = self.pedir("GET", "/api/colaboradores")
        self.assertEqual(len(self.json_de(bruto)["data"]), 12)

    def test_id_repetido_devolve_422(self):
        status, bruto, _ = self.pedir(
            "POST",
            "/api/colaboradores",
            {"id": "C0031", "nome": "Outra", "cargo": "vendedor", "data_admissao": "2027-03-01"},
        )
        self.assertEqual(status, 422)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "ID_REPETIDO")

    def test_salva_e_verifica_escala(self):
        escala = {
            "loja": "L004",
            "inicio": "2027-03-01",
            "fim": "2027-03-01",
            "trabalham": {"2027-03-01": ["C0031", "C0032", "C0033", "C0034", "C0035"]},
        }
        status, _, _ = self.pedir("POST", "/api/escala", escala)
        self.assertEqual(status, 200)

        status, bruto, _ = self.pedir("GET", "/api/escala")
        self.assertEqual(status, 200)
        self.assertEqual(
            self.json_de(bruto)["data"]["trabalham"]["2027-03-01"],
            ["C0031", "C0032", "C0033", "C0034", "C0035"],
        )

        status, bruto, _ = self.pedir("POST", "/api/escala/verificar", escala)
        self.assertEqual(status, 200)
        self.assertEqual(self.json_de(bruto)["data"], [])

    def test_json_invalido_devolve_400(self):
        status, bruto = self.pedir_bruto("POST", "/api/escala", b"{isso")
        self.assertEqual(status, 400)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "JSON_INVALIDO")

    def test_put_desligando_colaborador(self):
        status, bruto, _ = self.pedir(
            "PUT",
            "/api/colaboradores/C0031",
            {
                "id": "C0031",
                "nome": "Bianca Rocha",
                "cargo": "vendedor",
                "data_admissao": "2023-08-14",
                "data_desligamento": "2027-03-19",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(self.json_de(bruto)["data"]["data_desligamento"], "2027-03-19")
        _, bruto, _ = self.pedir("GET", "/api/colaboradores")
        desligada = [c for c in self.json_de(bruto)["data"] if c["id"] == "C0031"]
        self.assertEqual(desligada[0]["data_desligamento"], "2027-03-19")

    def test_put_id_inexistente_devolve_404(self):
        status, bruto, _ = self.pedir(
            "PUT",
            "/api/colaboradores/C9999",
            {"id": "C9999", "nome": "X", "cargo": "vendedor", "data_admissao": "2027-03-01"},
        )
        self.assertEqual(status, 404)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "COLABORADOR_NAO_ENCONTRADO")

    def test_sugerir_devolve_200_com_a_escala_aprovada(self):
        status, bruto, _ = self.pedir("POST", "/api/escala/sugerir", {})
        self.assertEqual(status, 200)
        escala = self.json_de(bruto)["data"]
        self.assertEqual(escala["loja"], "L004")
        self.assertEqual(escala["inicio"], "2027-03-01")
        self.assertEqual(escala["fim"], "2027-03-28")
        self.assertEqual(len(escala["trabalham"]), 27)  # 26/03 é feriado, ninguém trabalha
        # C4: gerar não grava nada; quem grava é o botão Salvar.
        self.assertFalse(self.caminhos.escala.exists())

    def test_sugerir_devolve_409_quando_nao_fecha(self):
        # Cobertura que o quadro não tem gente para cumprir: a instância vira impossível.
        self.caminhos.cobertura.write_text(
            "loja_id,seg,ter,qua,qui,sex,sab,dom\nL004,99,99,99,99,99,99,99\n",
            encoding="utf-8",
        )
        status, bruto, _ = self.pedir("POST", "/api/escala/sugerir", {})
        self.assertEqual(status, 409)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "SOLVER_SEM_SOLUCAO")

    def test_metodo_nao_previsto_responde_501(self):
        # PUT passou a ser suportado em /api/colaboradores/<id>; DELETE continua fora do contrato.
        status, _, _ = self.pedir("DELETE", "/api/escala")
        self.assertEqual(status, 501)


class Estaticos(Servidor):
    def test_serve_arquivo_existente(self):
        status, bruto, tipo = self.pedir("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", tipo)
        self.assertEqual(bruto, b"<h1>ok</h1>")

    def test_arquivo_inexistente_devolve_404(self):
        status, bruto, _ = self.pedir("GET", "/nao_existe.css")
        self.assertEqual(status, 404)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "ROTA_DESCONHECIDA")

    def test_painel_serve_a_pagina_de_leitura(self):
        # FR-009: /painel é rota fixa que entrega o painel dos funcionários.
        status, bruto, tipo = self.pedir("GET", "/painel")
        self.assertEqual(status, 200)
        self.assertIn("text/html", tipo)
        self.assertEqual(bruto, b"<h1>painel</h1>")

    def test_caminho_com_volta_nao_serve_arquivo_de_fora(self):
        status, bruto, _ = self.pedir("GET", "/../dados/lojas.csv")
        self.assertEqual(status, 404)
        self.assertEqual(self.json_de(bruto)["error"]["code"], "ROTA_DESCONHECIDA")


if __name__ == "__main__":
    unittest.main()
