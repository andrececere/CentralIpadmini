/**
 * Serviço de rotas da Central (Google Apps Script, grátis na sua conta Google).
 *
 * Por que existe: o iPad mini 1 (iOS 9) recusa os certificados dos serviços abertos de
 * busca de endereço e de rota. Ele aceita o Google. Então este script recebe o pedido
 * da Central, busca no OpenStreetMap (Nominatim/Photon) e nas rotas (Valhalla/OSRM)
 * e devolve o resultado para o iPad. Também lê feeds RSS de notícias (só texto) e a previsão do tempo da sua cidade.
 *
 * Como instalar (uma vez só, de preferência no computador):
 *  1. Abra https://script.google.com e clique em "Novo projeto".
 *  2. Apague o que estiver lá, cole TODO este arquivo e salve (ícone de disquete).
 *  3. Clique em "Implantar" > "Nova implantação" > engrenagem > "App da Web".
 *     - Executar como: Eu
 *     - Quem pode acessar: Qualquer pessoa
 *  4. Clique em "Implantar", autorize com sua conta e copie o "URL do app da Web".
 *  5. (Proteção, obrigatória) Configurações do projeto > Propriedades do script > adicione CHAVE com uma senha curta. Sem ela, o serviço não responde a ninguém.
 *  5b. (Opcional, só para a TV por Xtream na Central) Nada a configurar aqui: o endereço,
 *      o usuário e a senha do provedor ficam só no aparelho e são enviados junto com
 *      cada pedido; a senha nunca volta na resposta.
 *  5c. (Opcional, só para buscar vídeos no YouTube na Central) Crie também a propriedade YTKEY com uma chave
 *      da YouTube Data API v3 — o passo a passo completo está no README, na seção "Buscar no YouTube".
 *      Sem a YTKEY, o resto do serviço funciona normal e a aba YouTube só mostra os vídeos salvos.
 *  6. Na Central, em Ajustes > Avançado, cole o endereço e a mesma chave e toque em Testar.
 */

var UA = 'CentralIpadmini/1.5 (github.com/andrececere/CentralIpadmini)';

// Proteção: a chave fica nas "Propriedades do script" (Configurações do projeto), NÃO neste código.
// Sem a chave certa, o serviço responde "acesso negado". Também há um limite de pedidos por minuto.
// ATENÇÃO: a CHAVE é obrigatória. Se ela não estiver configurada nas Propriedades do script,
// o serviço nega todos os pedidos — nunca deixa passar sem chave.
var LIMITE_POR_MINUTO = 120;

function bloqueado(p) {
  var chave = PropertiesService.getScriptProperties().getProperty('CHAVE');
  if (!chave) return 'serviço sem chave configurada';
  if (p.k !== chave) return 'acesso negado';
  var cache = CacheService.getScriptCache(), k = 'rl:' + Math.floor(Date.now() / 60000);
  var n = +(cache.get(k) || 0) + 1;
  cache.put(k, String(n), 120);
  if (n > LIMITE_POR_MINUTO) return 'muitos pedidos, tente em 1 minuto';
  return '';
}

function doGet(e) {
  var p = (e && e.parameter) || {}, out;
  try {
    var b = bloqueado(p);
    if (b) out = { error: b };
    else if (p.a === 'geo') out = geocode(p.q || '', parseFloat(p.lat), parseFloat(p.lon));
    else if (p.a === 'route') out = route(+p.flat, +p.flon, +p.tlat, +p.tlon);
    else if (p.a === 'rss') out = rss((e.parameters && e.parameters.u) || [], +p.n || 25);
    else if (p.a === 'wx') out = weather(parseFloat(p.lat), parseFloat(p.lon));
    else if (p.a === 'final') out = finalUrl(p.u || '');
    else if (p.a === 'xt') out = xt(p.h || '', p.u || '', p.p || '', p.ac || '', p.cat || '');
    else if (p.a === 'yt') out = ytSearch(p.q || '', p.page || '');
    else if (p.a === 'ytcheck') out = ytCheck(p.id || '');
    else out = { ok: true, servico: 'Central rotas', versao: 5 };
  } catch (err) {
    out = { error: String(err) };
  }
  var json = JSON.stringify(out);
  var cb = p.callback;
  if (cb && /^[A-Za-z0-9_.]+$/.test(cb)) {
    return ContentService.createTextOutput(cb + '(' + json + ');').setMimeType(ContentService.MimeType.JAVASCRIPT);
  }
  return ContentService.createTextOutput(json).setMimeType(ContentService.MimeType.JSON);
}

function fetchJson(url) {
  var r = UrlFetchApp.fetch(url, { headers: { 'User-Agent': UA }, muteHttpExceptions: true, followRedirects: true });
  if (r.getResponseCode() !== 200) throw new Error('HTTP ' + r.getResponseCode());
  return JSON.parse(r.getContentText());
}

function geocode(q, lat, lon) {
  q = String(q).slice(0, 200);
  if (!q) return { results: [] };
  var cache = CacheService.getScriptCache(), key = 'g:' + Utilities.base64Encode(q.toLowerCase()).slice(0, 200);
  var hit = cache.get(key);
  if (hit) return JSON.parse(hit);
  var res = [], erros = [], temPos = !isNaN(lat) && !isNaN(lon);
  // 1) OpenStreetMap (Nominatim)
  try {
    var vb = temPos ? '&viewbox=' + (lon - 0.6) + ',' + (lat + 0.6) + ',' + (lon + 0.6) + ',' + (lat - 0.6) : '';
    var j = fetchJson('https://nominatim.openstreetmap.org/search?format=json&limit=7&countrycodes=br&accept-language=pt-BR' + vb + '&q=' + encodeURIComponent(q));
    res = j.map(function (r) {
      var parts = String(r.display_name).split(', ');
      return { n: parts[0], sub: parts.slice(1, 4).join(', '), lat: +r.lat, lon: +r.lon };
    });
  } catch (e1) { erros.push('osm'); }
  // 2) Esri (outra empresa: cobre quando o OpenStreetMap recusa os servidores do Google)
  if (!res.length) {
    try {
      var j3 = fetchJson('https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?f=json&maxLocations=7&countryCode=BRA&langCode=pt&outFields=PlaceName,Place_addr' +
        (temPos ? '&location=' + lon + ',' + lat : '') + '&SingleLine=' + encodeURIComponent(q));
      res = (j3.candidates || []).filter(function (c) { return c.score >= 70; }).map(function (c) {
        var at = c.attributes || {}, parts = String(c.address).split(', ');
        return { n: at.PlaceName || parts[0], sub: (at.Place_addr && at.Place_addr !== at.PlaceName ? at.Place_addr : parts.slice(1).join(', ')), lat: c.location.y, lon: c.location.x };
      });
    } catch (e3) { erros.push('esri'); }
  }
  // 3) Photon
  if (!res.length) {
    try {
      var j2 = fetchJson('https://photon.komoot.io/api/?limit=7' + (temPos ? '&lat=' + lat + '&lon=' + lon : '') + '&q=' + encodeURIComponent(q));
      res = (j2.features || []).map(function (f) {
        var pr = f.properties || {};
        return {
          n: pr.name || ((pr.street || '') + (pr.housenumber ? ', ' + pr.housenumber : '')),
          sub: [pr.city, pr.state].filter(function (x) { return x; }).join(', '),
          lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0]
        };
      });
    } catch (e4) { erros.push('photon'); }
  }
  if (!res.length && erros.length === 3) return { error: 'busca indisponível' };
  var out = { results: res };
  if (res.length) { try { cache.put(key, JSON.stringify(out), 21600); } catch (e2) {} }
  return out;
}

function route(flat, flon, tlat, tlon) {
  var q = {
    locations: [{ lat: flat, lon: flon }, { lat: tlat, lon: tlon }], costing: 'auto', alternates: 2,
    directions_options: { language: 'pt-BR', units: 'kilometers' }
  };
  var u = 'https://routing.openstreetmap.de/routed-car/route/v1/driving/' + flon + ',' + flat + ';' + tlon + ',' + tlat +
    '?overview=full&geometries=polyline6&steps=true&alternatives=true';
  var out;
  try {
    out = { src: 'valhalla', data: fetchJson('https://valhalla1.openstreetmap.de/route?json=' + encodeURIComponent(JSON.stringify(q))) };
  } catch (e1) {
    return { src: 'osrm', data: fetchJson(u) };
  }
  // em viagens longas o Valhalla costuma dar um caminho só: busca alternativas na outra fonte
  if (!out.data.alternates || !out.data.alternates.length) {
    try { out.osrm = fetchJson(u); } catch (e2) {}
  }
  return out;
}

/* ---------- Xtream Codes (TV ao vivo por categoria) ----------
   O painel do provedor responde a player_api.php. A senha do provedor vem junto
   com o pedido, é usada só para buscar no painel e NUNCA volta na resposta.
   Só TV ao vivo — sem VOD (filmes e séries). */
function xt(h, u, p, ac, cat) {
  h = String(h || '').replace(/^\s+|\s+$/g, '').replace(/\/+$/, '');
  if (!/^https?:\/\//i.test(h)) h = 'http://' + h;
  if (!h || !u || !p) return { error: 'falta endereço, usuário ou senha' };
  var isStreams = (ac === 'streams' || ac === 'get_live_streams');
  var url = h + '/player_api.php?username=' + encodeURIComponent(u) + '&password=' + encodeURIComponent(p) +
    '&action=' + (isStreams ? 'get_live_streams' : 'get_live_categories');
  if (isStreams) url += '&category_id=' + encodeURIComponent(cat || '');
  var j;
  try { j = fetchJson(url); } catch (e) { return { error: 'não consegui falar com o provedor' }; }
  if (!j || !(j instanceof Array)) return { error: 'provedor recusou o acesso' };
  return { data: j };
}

/* ---------- Busca de vídeos no YouTube (opcional) ----------
   Usa a API oficial do YouTube (YouTube Data API v3) com a chave de cada usuário,
   guardada na propriedade YTKEY (Configurações do projeto > Propriedades do script).
   A chave nunca sai daqui: a resposta só traz id, título, canal e miniatura.
   Sem a YTKEY, devolve erro e a aba YouTube continua só com os vídeos salvos.
   Cota atual: search.list tem um compartimento próprio de 100 chamadas por dia
   por chave; os demais métodos usam as 10.000 unidades/dia separadas. Por isso,
   cada página de busca conta como 1 dessas 100 chamadas. Os resultados ficam
   10 min no cache para não gastar cota à toa quando a mesma busca se repete.
   videoEmbeddable=true faz a busca trazer só vídeos que podem tocar dentro da
   Central; o token de página permite o botão "Mais resultados". */
function ytSearch(q, page) {
  q = String(q || '').replace(/^\s+|\s+$/g, '').slice(0, 100);
  page = String(page || '').slice(0, 200);
  if (!q) return { results: [], nextPageToken: '' };
  var key = PropertiesService.getScriptProperties().getProperty('YTKEY');
  if (!key) return { error: 'sem chave do YouTube configurada' };
  var cache = CacheService.getScriptCache();
  var ck = 'yt2:' + Utilities.base64Encode(q.toLowerCase() + '|' + page).slice(0, 200);
  var hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  var j;
  try {
    j = fetchJson('https://www.googleapis.com/youtube/v3/search?part=snippet&type=video' +
      '&videoEmbeddable=true&maxResults=25&q=' + encodeURIComponent(q) +
      (page ? '&pageToken=' + encodeURIComponent(page) : '') +
      '&key=' + encodeURIComponent(key));
  } catch (e) { return { error: 'busca no YouTube indisponível' }; }
  if (!j || j.error) return { error: 'busca no YouTube indisponível' };
  var out = [];
  (j.items || []).forEach(function (it) {
    var id = (it && it.id) || {}, sn = (it && it.snippet) || {};
    if (!id.videoId || !sn.title) return;
    var th = (sn.thumbnails && sn.thumbnails['default'] && sn.thumbnails['default'].url) || '';
    out.push({ id: id.videoId, title: String(sn.title), channel: String(sn.channelTitle || ''), thumb: th });
  });
  var res = { results: out, nextPageToken: String(j.nextPageToken || '') };
  try { cache.put(ck, JSON.stringify(res), 600); } catch (e2) {}
  return res;
}

/* Confere um vídeo colado manualmente antes de salvar: existe? o dono permite
   tocar incorporado em outros sites? videos.list custa 1 unidade da cota geral,
   não entra no compartimento de 100 buscas/dia. */
function ytCheck(id) {
  id = String(id || '').replace(/^\s+|\s+$/g, '');
  if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return { exists: false, embeddable: false, title: '' };
  var key = PropertiesService.getScriptProperties().getProperty('YTKEY');
  if (!key) return { error: 'sem chave do YouTube configurada' };
  var cache = CacheService.getScriptCache(), ck = 'ytc:' + id;
  var hit = cache.get(ck);
  if (hit) return JSON.parse(hit);
  var j;
  try {
    j = fetchJson('https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id=' +
      encodeURIComponent(id) + '&key=' + encodeURIComponent(key));
  } catch (e) { return { error: 'checagem no YouTube indisponível' }; }
  if (!j || j.error) return { error: 'checagem no YouTube indisponível' };
  var it = (j.items || [])[0];
  var res = it ? {
    exists: true,
    embeddable: !!(it.status && it.status.embeddable),
    title: String((it.snippet && it.snippet.title) || ''),
    channel: String((it.snippet && it.snippet.channelTitle) || '')
  } : { exists: false, embeddable: false, title: '' };
  try { cache.put(ck, JSON.stringify(res), 600); } catch (e2) {}
  return res;
}

/* ---------- Podcasts: endereço final do áudio ----------
   Segue os redirecionamentos (contadores de audiência etc.) sem baixar o episódio. */
function finalUrl(u) {
  if (!/^https?:\/\//.test(u)) return { error: 'endereço inválido' };
  for (var i = 0; i < 8; i++) {
    var r = UrlFetchApp.fetch(u, { headers: { 'User-Agent': UA, 'Range': 'bytes=0-1' }, muteHttpExceptions: true, followRedirects: false });
    var c = r.getResponseCode();
    if (c < 300 || c >= 400) break;
    var h = r.getAllHeaders(), loc = h.Location || h.location;
    if (!loc) break;
    if (/^\//.test(loc)) loc = u.match(/^https?:\/\/[^\/]+/)[0] + loc;
    u = loc;
  }
  return { url: u };
}

/* ---------- Notícias (RSS/Atom) ----------
   Só texto: título, fonte, data e um resumo curto. Busca em paralelo e guarda 15 min no cache. */
function rss(urls, n) {
  if (typeof urls === 'string') urls = [urls];
  urls = urls.filter(function (u) { return /^https?:\/\//.test(u); }).slice(0, 12);
  var cache = CacheService.getScriptCache(), items = [], errors = [], pend = [], keys = {};
  urls.forEach(function (u) {
    var k = 'r:' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, u));
    keys[u] = k;
    var hit = cache.get(k);
    if (hit) items = items.concat(JSON.parse(hit)); else pend.push(u);
  });
  if (pend.length) {
    var reqs = pend.map(function (u) { return { url: u, headers: { 'User-Agent': UA }, muteHttpExceptions: true, followRedirects: true }; });
    var resps = UrlFetchApp.fetchAll(reqs);
    resps.forEach(function (r, i) {
      var u = pend[i];
      try {
        if (r.getResponseCode() !== 200) throw new Error('HTTP ' + r.getResponseCode());
        var txt = r.getContentText();
        if (/encoding=["'](iso-8859-1|windows-1252|latin1)/i.test(txt.slice(0, 300))) txt = r.getContentText('ISO-8859-1');
        var its = parseFeed(txt);
        if (!its.length) throw new Error('feed vazio');
        try { cache.put(keys[u], JSON.stringify(its), 900); } catch (e) {}
        items = items.concat(its);
      } catch (err) { errors.push({ u: u, e: String(err.message || err) }); }
    });
  }
  items.sort(function (a, b) { return (b.d || 0) - (a.d || 0); });
  return { items: items.slice(0, Math.min(n, 60)), errors: errors };
}

function decodeEnt(s) {
  return s.replace(/&#(\d+);/g, function (m, c) { return String.fromCharCode(+c); })
    .replace(/&#x([0-9a-f]+);/gi, function (m, c) { return String.fromCharCode(parseInt(c, 16)); })
    .replace(/&nbsp;/g, ' ').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
}
function clean(s) {
  s = String(s || '').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1');
  // alguns feeds (ex.: Folha) mandam o HTML "embrulhado" duas vezes: decodifica e limpa em rodadas
  for (var i = 0; i < 3; i++) s = decodeEnt(s.replace(/<[^>]*>/g, ' '));
  s = s.replace(/<[^>]*>/g, ' ');
  return s.replace(/\s+/g, ' ').trim();
}
function tag(chunk, names) {
  for (var i = 0; i < names.length; i++) {
    var m = chunk.match(new RegExp('<' + names[i] + '(?:\\s[^>]*)?>([\\s\\S]*?)</' + names[i] + '>', 'i'));
    if (m) return m[1];
  }
  return '';
}
function parseFeed(txt) {
  var parts = txt.split(/<item[\s>]|<entry[\s>]/i);
  var head = parts.shift() || '';
  var src = clean(tag(head, ['title'])).slice(0, 40);
  var out = [];
  for (var i = 0; i < parts.length && out.length < 15; i++) {
    var c = parts[i];
    var t = clean(tag(c, ['title'])).slice(0, 180);
    if (!t) continue;
    var ds = clean(tag(c, ['pubDate', 'published', 'updated', 'dc:date']));
    var d = ds ? new Date(ds).getTime() : 0;
    var sum = clean(tag(c, ['description', 'summary'])).slice(0, 260);
    if (sum === t) sum = '';
    out.push({ t: t, s: src, d: isNaN(d) ? 0 : d, r: sum });
  }
  return out;
}

/* ---------- Tempo pela localização do aparelho ----------
   Mesmo formato do weather.json do robô. Arredonda a posição (~5 km) e guarda 15 min no cache. */
function weather(lat, lon) {
  if (isNaN(lat) || isNaN(lon)) return { error: 'sem posição' };
  var rl = Math.round(lat * 20) / 20, ro = Math.round(lon * 20) / 20;
  var cache = CacheService.getScriptCache(), key = 'w:' + rl + ',' + ro;
  var hit = cache.get(key);
  if (hit) return JSON.parse(hit);
  var j = fetchJson('https://api.open-meteo.com/v1/forecast?latitude=' + rl + '&longitude=' + ro +
    '&current=temperature_2m,weather_code,is_day' +
    '&hourly=precipitation_probability,precipitation,weather_code,wind_gusts_10m&forecast_hours=36' +
    '&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum' +
    '&timezone=auto&forecast_days=5');
  // nome da cidade: usa a posição exata (o ponto arredondado pode cair na água) e tem busca reserva
  var city = '', ck = 'c:' + rl + ',' + ro, c = cache.get(ck);
  if (!c) {
    try {
      var g = fetchJson('https://nominatim.openstreetmap.org/reverse?format=json&zoom=10&accept-language=pt-BR&lat=' + lat + '&lon=' + lon);
      var a = g.address || {};
      c = a.city || a.town || a.village || a.municipality || a.county || '';
    } catch (e1) {}
    if (!c) {
      try {
        var ph = fetchJson('https://photon.komoot.io/reverse?lat=' + lat + '&lon=' + lon);
        var pr = (ph.features && ph.features[0] && ph.features[0].properties) || {};
        c = pr.city || pr.county || pr.name || '';
      } catch (e3) {}
    }
    if (c) cache.put(ck, c, 21600);
  }
  city = c || '';
  var out = {
    city: city || 'Sua região', updated: Math.floor(Date.now() / 1000), source: 'open-meteo',
    current: { temperature_2m: j.current.temperature_2m, weather_code: j.current.weather_code, is_day: j.current.is_day },
    hourly: j.hourly, daily: j.daily
  };
  try { cache.put(key, JSON.stringify(out), 900); } catch (e2) {}
  return out;
}
