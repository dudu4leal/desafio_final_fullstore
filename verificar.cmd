@echo off
rem Verifica uma escala e imprime os pontos de atenção em JSON (CONTRATO.md).
rem Uso, a partir da raiz do repositório: verificar.cmd saida\escala.json
python -m backend.api.cli "%~1"
