/**
 * Serviço de rotas da Central (Google Apps Script, grátis na sua conta Google).
 *
 * Por que existe: o iPad mini 1 (iOS 9) recusa os certificados dos serviços abertos de
 * busca de endereço e de rota. Ele aceita o Google. Então este script recebe o pedido
 * da Central, busca no OpenStreetMap (Nominatim/Photon) e nas rotas (Valhalla/OSRM)
 * e devolve o resultado para o iPad.
 *
 * Como instalar (uma vez só, de preferência no computador):
 *  1. Abra https://script.google.com e clique em "Novo projeto".
 *  2. Apague o que estiver lá, cole TODO este arquivo e salve (ícone de disquete).
 *  3. Clique em "Implantar" > "Nova implantação" > engrenagem > "App da Web".
 *     - Executar como: Eu
 *     - Quem pode acessar: Qualquer pessoa
 *  4. Clique em "Implantar", autorize com sua conta e copie o "URL do app da Web".
 *  5. Na Central, em Ajustes > Serviço de rotas, cole o endereço e toque em Testar.
 */

var UA = 'CentralIpadmini/1.4 (github.com/andrececere/CentralIpadmini)';

function doGet(e) {
  var p = (e && e.parameter) || {}, out;
  try {
    if (p.a === 'geo') out = geocode(p.q || '', parseFloat(p.lat), parseFloat(p.lon));
    else if (p.a === 'route') out = route(+p.flat, +p.flon, +p.tlat, +p.tlon);
    else out = { ok: true, servico: 'Central rotas', versao: 1 };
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
  var res = [];
  try {
    var vb = '';
    if (!isNaN(lat) && !isNaN(lon)) vb = '&viewbox=' + (lon - 0.6) + ',' + (lat + 0.6) + ',' + (lon + 0.6) + ',' + (lat - 0.6);
    var j = fetchJson('https://nominatim.openstreetmap.org/search?format=json&limit=7&countrycodes=br&accept-language=pt-BR' + vb + '&q=' + encodeURIComponent(q));
    res = j.map(function (r) {
      var parts = String(r.display_name).split(', ');
      return { n: parts[0], sub: parts.slice(1, 4).join(', '), lat: +r.lat, lon: +r.lon };
    });
  } catch (e1) {
    var bias = (!isNaN(lat) && !isNaN(lon)) ? '&lat=' + lat + '&lon=' + lon : '';
    var j2 = fetchJson('https://photon.komoot.io/api/?limit=7' + bias + '&q=' + encodeURIComponent(q));
    res = (j2.features || []).map(function (f) {
      var pr = f.properties || {};
      return {
        n: pr.name || ((pr.street || '') + (pr.housenumber ? ', ' + pr.housenumber : '')),
        sub: [pr.city, pr.state].filter(function (x) { return x; }).join(', '),
        lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0]
      };
    });
  }
  var out = { results: res };
  try { cache.put(key, JSON.stringify(out), 21600); } catch (e2) {}
  return out;
}

function route(flat, flon, tlat, tlon) {
  var q = {
    locations: [{ lat: flat, lon: flon }, { lat: tlat, lon: tlon }], costing: 'auto', alternates: 2,
    directions_options: { language: 'pt-BR', units: 'kilometers' }
  };
  try {
    return { src: 'valhalla', data: fetchJson('https://valhalla1.openstreetmap.de/route?json=' + encodeURIComponent(JSON.stringify(q))) };
  } catch (e1) {
    var u = 'https://routing.openstreetmap.de/routed-car/route/v1/driving/' + flon + ',' + flat + ';' + tlon + ',' + tlat +
      '?overview=full&geometries=polyline6&steps=true&alternatives=true';
    return { src: 'osrm', data: fetchJson(u) };
  }
}
