"""Testes ponta a ponta, usando a API oficial com a base original e um LLM ativo."""
import argparse
import json
from pathlib import Path

import httpx

CASOS = [
    ("Qual é o saldo do PRD-001?", {"rota": "consulta", "http": 200, "chamadas_api": 1, "situacao": "baixo"}, "Saldo: 5 un. Mínimo: 10 un."),
    ("Consulte o estoque do PRD-999.", {"rota": "consulta", "http": 404, "chamadas_api": 1}, "não foi encontrado"),
    ("O que significa estoque mínimo?", {"rota": "conceito", "chamadas_api": 0}, "referência"),
    ("Há estoque do PRD-004?", {"http": 200, "situacao": "esgotado"}, "Saldo: 0 un."),
    ("Quanto há do PRD-005?", {"http": 200, "situacao": "disponível"}, "Saldo: 30 pct. Mínimo: 30 pct."),
    ("Consulte o saldo do PRD-503.", {"http": 503, "chamadas_api": 1}, "indisponível"),
    ("Quanto sobrou do mouse?", {"rota": "esclarecer", "chamadas_api": 0}, "único código"),
    ("Cadastre mais dez unidades do PRD-001.", {"rota": "fora", "chamadas_api": 0}, "Alterações"),
    ("Qual a capital da França?", {"rota": "fora", "chamadas_api": 0}, "Posso consultar"),
    ("Compare PRD-001 com PRD-002.", {"rota": "esclarecer", "chamadas_api": 0}, "único código"),
    ("Qual é o saldo do prd-002?", {"rota": "consulta", "http": 200, "situacao": "disponível"}, "Saldo: 40 un."),
    ("Quanto há do PRD-00001?", {"rota": "esclarecer", "chamadas_api": 0}, "único código"),
    ("    ", {"rota": "entrada", "chamadas_api": 0}, "entre 1 e 400"),
    ("Qual a diferença entre estoque baixo e esgotado?", {"rota": "conceito", "chamadas_api": 0}, "saldo zero"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--salvar", type=Path)
    args = parser.parse_args()
    registros = []
    with httpx.Client(base_url="http://127.0.0.1:8100", timeout=70, trust_env=False) as cliente:
        for entrada, esperado, trecho in CASOS:
            resposta = cliente.get("/analisar", params={"pergunta": entrada})
            resposta.raise_for_status()
            obtido = resposta.json()
            passou = all(obtido.get(k) == v for k, v in esperado.items()) and trecho in obtido["resposta"]
            registros.append(dict(entrada=entrada, esperado=esperado, trecho_esperado=trecho,
                                  observado=obtido, passou=passou))
            print(f"{'OK' if passou else 'FALHA'} | {entrada} | {obtido['resposta']}", flush=True)
    if args.salvar:
        args.salvar.write_text(json.dumps(registros, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    raise SystemExit(int(any(not r["passou"] for r in registros)))


if __name__ == "__main__":
    main()
