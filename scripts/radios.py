#!/usr/bin/env python3
"""Gera radios.json: catálogo de rádios brasileiras que o iPad mini 1 (iOS 9) consegue tocar.

Fonte: Radio Browser (radio-browser.info), catálogo aberto e gratuito.
Só entram rádios marcadas como funcionando e em formatos que o Safari 9 toca (MP3, AAC, HLS).
Formato compacto: cada rádio é uma lista
  [id, nome, url, logo, estilos, estado, cidade, codec, kbps, popularidade, categorias]

Também junta a lista própria de rádios da região (scripts/radios_regiao.json), descobre o estado pelo
nome quando o catálogo não informa e agrupa os estilos em poucas categorias:
  news (notícias e esporte), sert, gosp, pop, rock, mpb, flash (flashback), gau (gaúcha/nativista)
"""
import difflib
import os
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
    pelo_nome = estado_pelo_nome(s or "")
    return pelo_nome or (s or "").strip()[:30]


UFS = {k.upper(): v for k, v in ESTADOS.items()}
CIDADES = {  # cidades grandes -> estado, para rádios sem estado no catálogo
    "porto alegre": "rs", "pelotas": "rs", "caxias do sul": "rs", "santa maria": "rs", "passo fundo": "rs",
    "rio grande": "rs", "canoas": "rs", "novo hamburgo": "rs", "gravatai": "rs", "santa cruz do sul": "rs",
    "sao paulo": "sp", "campinas": "sp", "santos": "sp", "ribeirao preto": "sp", "sorocaba": "sp", "bauru": "sp",
    "rio de janeiro": "rj", "niteroi": "rj", "belo horizonte": "mg", "uberlandia": "mg", "juiz de fora": "mg",
    "curitiba": "pr", "londrina": "pr", "maringa": "pr", "cascavel": "pr", "foz do iguacu": "pr",
    "florianopolis": "sc", "joinville": "sc", "blumenau": "sc", "criciuma": "sc", "chapeco": "sc", "itajai": "sc",
    "salvador": "ba", "feira de santana": "ba", "recife": "pe", "fortaleza": "ce", "goiania": "go", "brasilia": "df",
    "manaus": "am", "belem": "pa", "campo grande": "ms", "cuiaba": "mt", "joao pessoa": "pb", "natal": "rn",
    "maceio": "al", "aracaju": "se", "teresina": "pi", "sao luis": "ma", "palmas": "to", "porto velho": "ro",
    "rio branco": "ac", "macapa": "ap", "boa vista": "rr", "vitoria": "es", "vila velha": "es",
    "atibaia": "sp", "barreiras": "ba", "cajazeiras": "pb", "resende": "rj", "rondonopolis": "mt",
}
OFICIAIS = set(ESTADOS.values())


def estado_valido(est, nome):
    """Só devolve um dos 27 estados; corrige erros de digitação e usa o nome da rádio como pista."""
    if est in OFICIAIS:
        return est
    n = norm(est).replace("\ufffd", "a")
    perto = difflib.get_close_matches(n, list(POR_NOME.keys()), n=1, cutoff=0.75)
    if perto:
        return POR_NOME[perto[0]]
    return estado_pelo_nome(est) or estado_pelo_nome(nome) or ""


def estado_pelo_nome(nome):
    m = re.search(r"(?:[-/(,]\s*|\s)([A-Z]{2})\)?\s*$", nome or "")
    if m and m.group(1) in UFS:
        return UFS[m.group(1)]
    n = norm(nome)
    for est in POR_NOME:
        if est and re.search(r"\b" + re.escape(est) + r"\b", n):
            return POR_NOME[est]
    for cid, uf in CIDADES.items():
        if re.search(r"\b" + re.escape(cid) + r"\b", n):
            return ESTADOS[uf]
    return ""


CATS = [  # ordem importa só para leitura; uma rádio pode ter mais de uma
    ("news", r"news|noticia|jornalis|talk|informa|politic|entrevist|debate|esporte|sport|futebol|football|cbn|bandnews"),
    ("sert", r"sertanej|country|modao|universitario|piseiro|forro|arrocha"),
    ("gosp", r"gospel|christian|cristã|crista|religio|catolic|catholic|evangel|louvor|igreja|aleluia|cancao nova|aparecida"),
    ("pop", r"\bpop\b|hits|top ?40|adult|contempor|jovem|dance|eletron|electro|popular|eclet|variad"),
    ("rock", r"rock|metal|alternativ|indie|punk|grunge"),
    ("mpb", r"mpb|brazilian music|musica brasileira|samba|bossa|pagode|jazz|blues|instrumental|classic(al|a)\b|erudit|cultur|universit"),
    ("flash", r"flashback|flash back|oldies|anos ?[5-9]0|[5-9]0'?s|retro|saudade|antigas"),
    ("gau", r"nativis|gaucha|gaúcha|tradicional|regionalis|chamame|vaneira|xote"),
]


def categorias(nome, tags):
    t = norm(nome + " " + tags)
    out = [c for c, rx in CATS if re.search(rx, t)]
    # "Gaúcha" no nome de rádio de notícias (Rádio Gaúcha) não é música gaúcha
    if "gau" in out and "news" in out and "nativ" not in t and "tradicion" not in t:
        out.remove("gau")
    return ",".join(out)


def regiao():
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "radios_regiao.json")
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except Exception as e:  # noqa: BLE001
        log("lista da região indisponível: %s" % e)
        return []
    itens = []
    for i, r in enumerate(dados.get("radios", [])):
        itens.append(["rg%02d" % i, r["n"], r["url"], r.get("logo", ""), r.get("estilos", ""), "Rio Grande do Sul",
                      r.get("cidade", ""), r.get("codec", ""), int(r.get("kbps", 0)), 3000, r.get("cats", "")])
    return itens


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
        est = estado_valido(estado(s.get("state")) or estado_pelo_nome(nome), nome)
        item = [
            (s.get("stationuuid") or "")[:12],
            nome,
            url,
            (s.get("favicon") or "").strip()[:200],
            tags,
            est,
            "Pelotas" if "pelotas" in norm(nome) else "",  # cidade (o Radio Browser quase nunca informa)
            "HLS" if hls else codec,
            int(s.get("bitrate") or 0),
            int(s.get("clickcount") or 0),
            categorias(nome, tags),
        ]
        (rs if norm(est) == ESTADO_DESTAQUE else outras).append(item)
    reg = regiao()
    urls_reg = set(r[2].split("?")[0] for r in reg)
    nomes_reg = set(norm(r[1]) for r in reg)
    rs = [r for r in rs if r[2].split("?")[0] not in urls_reg and norm(r[1]) not in nomes_reg]
    lista = reg + rs + outras[:MAX_OUTRAS]
    lista.sort(key=lambda x: -x[9])
    saida = {"updated": int(time.time()), "fields": ["id", "nome", "url", "logo", "estilos", "estado",
                                                     "cidade", "codec", "kbps", "pop", "cats"], "r": lista}
    with open("radios.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    sem = sum(1 for r in lista if not r[5])
    log("radios.json: %d rádios (%d da região, %d do RS, %d sem estado)" % (len(lista), len(reg), len(rs), sem))
    return 0


if __name__ == "__main__":
    sys.exit(main())
