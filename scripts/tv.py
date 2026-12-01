#!/usr/bin/env python3
"""Monta tv.json: canais de TV gratuitos e legais em português (24h), testados.

Fontes públicas:
  - iptv-org (lista de canais abertos por país e idioma): Brasil e português
  (inclui os canais gratuitos do Pluto TV e Samsung TV Plus)
Formato de saída (enxuto, para o iPad baixar rápido):
  {"updated": ..., "c": [[nome, url, logo, categoria, antigo], ...]}
  antigo = 1 quando o canal deve abrir em iPads com iOS 9 (6º campo: endereço http para eles, se diferente) (vídeo em TS/H.264 e servidor por http
  ou com certificado que o iOS 9 reconhece); a lista mantém todos, o aparelho só reordena.
"""
import concurrent.futures as cf
import socket
import ssl
import urllib.parse
import json
import re
import sys
import time
import unicodedata
import urllib.request

FONTES = [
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
# canais pagos (por assinatura): na lista pública costumam ser retransmissões não autorizadas
PAGOS = (r"telecine|globonews|globo news|sportv|premiere|combate|megapix|\bespn|\baxn|disney|cartoon network|nickelodeon|nick ?jr|nickonline|"
         r"tooncast|\bhbo|warner|\btnt\b|space\b|\bfox\b|discovery|history|nat ?geo|national geographic|sony channel|studio universal|"
         r"universal (tv|channel)|\btlc\b|lifetime|a&e|\bamc\b|paramount|\bmtv\b|multishow|\bgnt\b|canal viva|\bgloob|canal brasil|"
         r"\bsyfy|\bcnn\b|bandsports|band sports|eurochannel|mytime movie|\btv globo|globoplay|\bsic tv|trace (urban|brazuca|toca)")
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


RUIM = ("let's encrypt", "google trust", "zerossl", "ssl.com")  # raízes que o iOS 9 não conhece
_cert = {}


def cert_ok(host):
    if host in _cert:
        return _cert[host]
    ok = False
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=6) as so:
            with ctx.wrap_socket(so, server_hostname=host) as ss:
                emissor = " ".join(v for par in ss.getpeercert().get("issuer", ()) for k, v in par).lower()
        ok = not any(r in emissor for r in RUIM)
    except Exception:  # noqa: BLE001
        ok = False
    _cert[host] = ok
    return ok


def abre(url, n=65536):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.geturl(), r.read(n), r.headers.get("Content-Type", "")


def http_de(url):
    return url if url.startswith("http:") else "http:" + url[6:]


def acessivel(url):
    """iOS 9 só é garantido por http puro: a versão http do endereço precisa responder
    sem redirecionar para https em nenhum momento."""
    try:
        final, ini, _ = abre(http_de(url), 1024)
        return final.startswith("http:") and len(ini) > 0
    except Exception:  # noqa: BLE001
        return False


def antigo(final, txt):
    """Formato: precisa de TS com H.264 (sem HEVC/fMP4, que só chegaram no iOS 10)."""
    try:
        if not acessivel(final):
            return 0
        if "#EXT-X-STREAM-INF" in txt:
            linhas = txt.splitlines()
            var = None
            for i, l in enumerate(linhas):
                if l.startswith("#EXT-X-STREAM-INF"):
                    if re.search(r"hvc1|hev1|dvh1", l, re.I):
                        continue
                    alt = re.search(r"RESOLUTION=\d+x(\d+)", l)
                    if alt and int(alt.group(1)) > 1080:
                        continue
                    for j in range(i + 1, len(linhas)):
                        if linhas[j] and not linhas[j].startswith("#"):
                            var = urllib.parse.urljoin(final, linhas[j].strip())
                            break
                    break
            if not var:
                return 0
            if not acessivel(var):
                return 0
            final, ini, _ = abre(http_de(var))
            txt = ini.decode("utf-8", "replace")
        if "#EXT-X-MAP" in txt or re.search(r"\.(m4s|mp4|cmfv)(\?|$)", txt, re.M):
            return 0
        seg = next((l.strip() for l in txt.splitlines() if l.strip() and not l.startswith("#")), None)
        if seg and not acessivel(urllib.parse.urljoin(final, seg)):
            return 0
        return 1
    except Exception:  # noqa: BLE001
        return 0


def testa(it):
    """Canal vale se a lista HLS responde (ou o vídeo começa a chegar)."""
    try:
        final, ini, ct = abre(it["u"])
        if not (b"#EXTM3U" in ini or "mpegurl" in ct.lower() or "video" in ct.lower() or "mp2t" in ct.lower()):
            return None
    except Exception:  # noqa: BLE001
        return None
    # iPad antigo: testa o caminho inteiro por http; se passar, guarda esse endereço à parte
    it["a"], it["h"] = 0, ""
    if acessivel(final):
        try:
            f2, i2, _ = abre(http_de(final))
            if (antigo(f2, i2.decode("utf-8", "replace")) if b"#EXTM3U" in i2 else 1):
                it["a"], it["h"] = 1, http_de(final)
        except Exception:  # noqa: BLE001
            pass
    return it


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
            # jmp2.uk = canais oficiais gratuitos do Pluto TV / Samsung TV Plus (mesmo com nome de marca paga)
            if re.search(PAGOS, norm(it["n"])) and "pluto" not in norm(it["n"]) and "jmp2.uk" not in it["u"]:
                continue
            vistos.add(chave)
            it["n"] = re.sub(r"\s*\((\d+p|\d+i)\)|\s*\[[^\]]*\]", "", it["n"]).strip()
            it["c"] = categoria(it)
            it["o"] = origem
            todos.append(it)
        log("%s: %d canais novos" % (url, len(todos) - n0))
    with cf.ThreadPoolExecutor(32) as ex:
        ok = [r for r in ex.map(testa, todos) if r]
    log("no ar: %d de %d (para iPad antigo: %d)" % (len(ok), len(todos), sum(x["a"] for x in ok)))
    ordem = {"pluto": 0, "samsung": 1, "iptv": 2}
    ok.sort(key=lambda x: (ordem.get(x["o"], 3), norm(x["n"])))
    saida = {"updated": int(time.time()), "cats": [[c, r] for c, r, _ in CATS],
             "c": [[x["n"], x["u"], x["logo"], x["c"], x["a"]] + ([x["h"]] if x["a"] and x["h"] != x["u"] else []) for x in ok[:MAX]]}
    with open("tv.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    log("tv.json: %d canais" % len(saida["c"]))


if __name__ == "__main__":
    main()
