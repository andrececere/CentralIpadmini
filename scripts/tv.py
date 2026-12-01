#!/usr/bin/env python3
"""Monta tv.json: canais de TV gratuitos e legais em português (24h), testados.

Fontes públicas:
  - iptv-org (lista de canais abertos por país e idioma): Brasil e português
  - Pluto TV e Samsung TV Plus do Brasil (canais gratuitos com propaganda), via i.mjh.nz
Formato de saída (enxuto, para o iPad baixar rápido):
  {"updated": ..., "c": [[nome, url, logo, categoria], ...]}
"""
import concurrent.futures as cf
import json
import re
import sys
import time
import unicodedata
import urllib.request

FONTES = [
    ("pluto", "https://i.mjh.nz/PlutoTV/br.m3u8"),
    ("samsung", "https://i.mjh.nz/SamsungTVPlus/br.m3u8"),
    ("iptv", "https://iptv-org.github.io/iptv/countries/br.m3u"),
    ("iptv", "https://iptv-org.github.io/iptv/languages/por.m3u"),
]
UA = "Mozilla/5.0 (iPad; CPU OS 9_3_5 like Mac OS X) AppleWebKit/601.1.46 (KHTML, like Gecko) Version/9.0 Mobile/13G36 Safari/601.1"
MAX = 400

CATS = [  # (código, rótulo, padrão no grupo/nome)
    ("filmes", "Filmes", r"movie|film|cinema|filme"),
    ("series", "Séries", r"series|serie|seriado|drama|novela|sitcom|classic tv"),
    ("infantil", "Infantil", r"kids|infantil|crianc|anima|desenho|cartoon|family|familia"),
    ("noticias", "Notícias", r"news|noticia|jornal"),
    ("esporte", "Esporte", r"sport|esporte|futebol|luta|fight"),
    ("musica", "Música", r"music|musica|clipe"),
    ("doc", "Documentários", r"document|doc|natureza|nature|ciencia|science|history|historia|viagem|travel|culinar|cooking|food"),
    ("variedades", "Variedades", r"entertain|entreten|variedad|comedy|comedia|reality|lifestyle|general|geral|auditorio"),
    ("religiao", "Religião", r"relig|gospel|crist|catolic|evangel|igreja"),
]
EXCLUIR = r"xxx|adult|porn|erotic|\[geo-?blocked\]|shop|televendas|compras|loja|cassino|casino|aposta|bet"


def log(m):
    print(m, file=sys.stderr, flush=True)


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def baixar(url, n=2000000, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(n).decode("utf-8", "replace")


def ler_m3u(txt):
    itens, info = [], None
    for linha in txt.splitlines():
        linha = linha.strip()
        if linha.startswith("#EXTINF"):
            nome = linha.rsplit(",", 1)[-1].strip()
            attrs = dict(re.findall(r'([a-z\-]+)="([^"]*)"', linha))
            info = {"n": nome, "logo": attrs.get("tvg-logo", ""), "g": attrs.get("group-title", ""), "lang": attrs.get("tvg-language", "")}
        elif linha and not linha.startswith("#") and info:
            info["u"] = linha
            itens.append(info)
            info = None
    return itens


def categoria(it):
    t = norm(it["g"] + " " + it["n"])
    for c, _, rx in CATS:
        if re.search(rx, t):
            return c
    return "variedades"


def testa(it):
    """Canal vale se a lista HLS responde (ou o vídeo começa a chegar)."""
    try:
        req = urllib.request.Request(it["u"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            ini = r.read(2048)
            ct = r.headers.get("Content-Type", "")
        if b"#EXTM3U" in ini or "mpegurl" in ct.lower() or "video" in ct.lower() or "mp2t" in ct.lower():
            return it
    except Exception:  # noqa: BLE001
        return None
    return None


def main():
    vistos, todos = set(), []
    for origem, url in FONTES:
        try:
            itens = ler_m3u(baixar(url))
        except Exception as e:  # noqa: BLE001
            log("fonte falhou %s: %s" % (url, e))
            continue
        n0 = len(todos)
        for it in itens:
            chave = norm(it["n"])
            if not it["u"].startswith("http") or chave in vistos or re.search(EXCLUIR, norm(it["n"] + " " + it["g"])):
                continue
            if origem == "iptv" and "[not 24/7]" in it["n"].lower():
                continue
            vistos.add(chave)
            it["n"] = re.sub(r"\s*\((\d+p|\d+i)\)|\s*\[[^\]]*\]", "", it["n"]).strip()
            it["c"] = categoria(it)
            it["o"] = origem
            todos.append(it)
        log("%s: %d canais novos" % (url, len(todos) - n0))
    with cf.ThreadPoolExecutor(32) as ex:
        ok = [r for r in ex.map(testa, todos) if r]
    log("no ar: %d de %d" % (len(ok), len(todos)))
    ordem = {"pluto": 0, "samsung": 1, "iptv": 2}
    ok.sort(key=lambda x: (ordem.get(x["o"], 3), norm(x["n"])))
    saida = {"updated": int(time.time()), "cats": [[c, r] for c, r, _ in CATS],
             "c": [[x["n"], x["u"], x["logo"], x["c"]] for x in ok[:MAX]]}
    with open("tv.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    log("tv.json: %d canais" % len(saida["c"]))


if __name__ == "__main__":
    main()
