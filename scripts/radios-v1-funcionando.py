#!/usr/bin/env python3
"""Gera radios.json: catálogo de rádios brasileiras que o iPad mini 1 (iOS 9) consegue tocar.

Fonte: Radio Browser (radio-browser.info), catálogo aberto e gratuito.
Só entram rádios marcadas como funcionando e em formatos que o Safari 9 toca (MP3, AAC, HLS).
Formato compacto: cada rádio é uma lista
  [id, nome, url, logo, estilos, estado, cidade, codec, kbps, popularidade]
"""
import json
import random
import re
import sys
import time
import unicodedata
import urllib.request

UA = "CentralIpadmini/1.0 (github.com/andrececere)"
SERVIDORES = ["de1.api.radio-browser.info", "nl1.api.radio-browser.info", "at1.api.radio-browser.info",
              "fi1.api.radio-browser.info", "all.api.radio-browser.info"]
ESTADO_DESTAQUE = "rio grande do sul"   # todas as rádios do RS entram, mesmo as menos populares
MAX_OUTRAS = 3000                        # das demais, as mais populares


def log(*a):
    print(*a, file=sys.stderr)


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


def baixar():
    srv = SERVIDORES[:-1]
    random.shuffle(srv)
    srv += SERVIDORES[-1:]
    for host in srv:
        url = ("https://%s/json/stations/search?countrycode=BR&hidebroken=true"
               "&order=clickcount&reverse=true&limit=100000" % host)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                dados = json.loads(r.read().decode("utf-8", "replace"))
            log("%s: %d rádios" % (host, len(dados)))
            return dados
        except Exception as e:  # noqa: BLE001
            log("%s falhou: %s" % (host, e))
            time.sleep(3)
    return None


ESTADOS = {
    "rs": "Rio Grande do Sul", "sc": "Santa Catarina", "pr": "Paraná", "sp": "São Paulo", "rj": "Rio de Janeiro",
    "mg": "Minas Gerais", "es": "Espírito Santo", "ba": "Bahia", "pe": "Pernambuco", "ce": "Ceará", "go": "Goiás",
    "df": "Distrito Federal", "am": "Amazonas", "pa": "Pará", "ms": "Mato Grosso do Sul", "mt": "Mato Grosso",
    "pb": "Paraíba", "rn": "Rio Grande do Norte", "al": "Alagoas", "se": "Sergipe", "pi": "Piauí", "ma": "Maranhão",
    "to": "Tocantins", "ro": "Rondônia", "ac": "Acre", "ap": "Amapá", "rr": "Roraima",
}
POR_NOME = {norm(v): v for v in ESTADOS.values()}


def estado(s):
    n = norm(s)
    if n in ESTADOS:
        return ESTADOS[n]
    if n in POR_NOME:
        return POR_NOME[n]
    for k, v in POR_NOME.items():
        if k and k in n:
            return v
    return (s or "").strip()[:30]


def main():
    dados = baixar()
    if not dados:
        log("Nenhum servidor respondeu; mantendo o radios.json anterior.")
        return 0
    vistos, rs, outras = set(), [], []
    for s in dados:
        if not s.get("lastcheckok"):
            continue
        codec = (s.get("codec") or "").upper()
        hls = bool(s.get("hls"))
        if not (hls or codec in ("MP3", "AAC", "AAC+")):
            continue
        url = (s.get("url_resolved") or s.get("url") or "").strip()
        if not url.startswith("http"):
            continue
        nome = re.sub(r"\s+", " ", (s.get("name") or "").strip())[:60]
        if not nome:
            continue
        chave = norm(nome) + "|" + url.split("?")[0]
        if chave in vistos:
            continue
        vistos.add(chave)
        tags = ", ".join([t.strip() for t in (s.get("tags") or "").split(",") if t.strip()][:4])[:60]
        est = estado(s.get("state"))
        item = [
            (s.get("stationuuid") or "")[:12],
            nome,
            url,
            (s.get("favicon") or "").strip()[:200],
            tags,
            est,
            "",  # cidade (o Radio Browser nem sempre informa; fica para o futuro)
            "HLS" if hls else codec,
            int(s.get("bitrate") or 0),
            int(s.get("clickcount") or 0),
        ]
        (rs if norm(est) == ESTADO_DESTAQUE else outras).append(item)
    lista = rs + outras[:MAX_OUTRAS]
    lista.sort(key=lambda x: -x[9])
    saida = {"updated": int(time.time()), "fields": ["id", "nome", "url", "logo", "estilos", "estado",
                                                     "cidade", "codec", "kbps", "pop"], "r": lista}
    with open("radios.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    log("radios.json: %d rádios (%d do RS)" % (len(lista), len(rs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
