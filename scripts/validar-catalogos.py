#!/usr/bin/env python3
"""Valida os catálogos gerados (radios.json e tv.json) antes de publicar.

Uso: python3 scripts/validar-catalogos.py [radios.json] [tv.json]
Sai com erro (código 1) se algum arquivo estiver inválido, vazio demais
ou com entradas sem nome ou sem endereço — nesse caso o robô não salva
nada e o catálogo antigo continua no ar.
"""
import json
import sys
import time


def erro(msg):
    print("VALIDAÇÃO FALHOU: " + msg, file=sys.stderr)
    sys.exit(1)


def carrega(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        erro("arquivo não encontrado: " + caminho)
    except json.JSONDecodeError as e:
        erro(caminho + " não é um JSON válido: " + str(e))


def valida_radios(caminho):
    d = carrega(caminho)
    if not isinstance(d, dict):
        erro("radios.json: esperado um objeto JSON")
    if not isinstance(d.get("updated"), int) or d["updated"] <= 0:
        erro("radios.json: campo 'updated' inválido")
    if d["updated"] > int(time.time()) + 86400:
        erro("radios.json: campo 'updated' está no futuro")
    campos = d.get("fields")
    if not isinstance(campos, list) or len(campos) != 11:
        erro("radios.json: campo 'fields' deve ter 11 nomes")
    radios = d.get("r")
    if not isinstance(radios, list) or len(radios) < 500:
        erro("radios.json: poucas rádios (%s); esperado pelo menos 500"
             % (len(radios) if isinstance(radios, list) else "inválido"))
    for i, r in enumerate(radios):
        if not isinstance(r, list) or len(r) != 11:
            erro("radios.json: rádio %d não tem 11 campos" % i)
        if not r[0] or not r[1]:
            erro("radios.json: rádio %d sem id ou sem nome" % i)
        if not isinstance(r[2], str) or not r[2].startswith(("http://", "https://")):
            erro("radios.json: rádio %d sem endereço válido" % i)
    print("radios.json: ok (%d rádios)" % len(radios))


def valida_tv(caminho):
    d = carrega(caminho)
    if not isinstance(d, dict):
        erro("tv.json: esperado um objeto JSON")
    if not isinstance(d.get("updated"), int) or d["updated"] <= 0:
        erro("tv.json: campo 'updated' inválido")
    if d["updated"] > int(time.time()) + 86400:
        erro("tv.json: campo 'updated' está no futuro")
    canais = d.get("c")
    if not isinstance(canais, list) or len(canais) < 50:
        erro("tv.json: poucos canais (%s); esperado pelo menos 50"
             % (len(canais) if isinstance(canais, list) else "inválido"))
    for i, c in enumerate(canais):
        if not isinstance(c, list) or len(c) not in (5, 6):
            erro("tv.json: canal %d deve ter 5 ou 6 campos" % i)
        if not c[0] or not c[3]:
            erro("tv.json: canal %d sem nome ou sem categoria" % i)
        if not isinstance(c[1], str) or not c[1].startswith(("http://", "https://")):
            erro("tv.json: canal %d sem endereço válido" % i)
    print("tv.json: ok (%d canais)" % len(canais))


if __name__ == "__main__":
    valida_radios(sys.argv[1] if len(sys.argv) > 1 else "radios.json")
    valida_tv(sys.argv[2] if len(sys.argv) > 2 else "tv.json")
    print("Catálogos válidos.")
