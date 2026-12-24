/* Mil Tecidos · Simulador de cortina sob medida
   Lê a configuração de window.MT.sim (gerada de src/dados/simulador.json). */
(function(){
"use strict";
const MT = window.MT; if (!MT || !MT.sim) return;
const C = MT.sim, IMG = MT.img;

/* ---------- utilitários ---------- */
const num = v => { const n = parseFloat(String(v ?? "").replace(/\s/g,"").replace(",", ".")); return isFinite(n) && n > 0 ? n : 0; };
// medida em metros; aceita 3,20 · 3.20 · 3m20 e entende 320 como centímetros e 3200 como milímetros
const med = v => { const m = String(v ?? "").match(/^\s*(\d+)\s*m\s*(\d{1,2})\s*$/i); const n = m ? +m[1] + +m[2].padEnd(2, "0") / 100 : num(v); return n >= 1000 ? n / 1000 : n >= 30 ? n / 100 : n; };
const tem = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const MAX_L = 30, MAX_A = 12, MIN = .2; // limites de uma parede de verdade, em metros
const up10 = v => Math.ceil(v * 10 - 1e-9) / 10;
const brl = v => v.toLocaleString("pt-BR", {style:"currency", currency:"BRL"});
const fm = v => v.toLocaleString("pt-BR", {minimumFractionDigits:2, maximumFractionDigits:2}) + " m";
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const clampQ = q => Math.max(1, Math.min(30, parseInt(q) || 1));
const ICON_OK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';

/* ---------- regras ---------- */
function trilhoOk(tk, s){
  const t = C.trilhos[tk], m = C.modelos[s.modelo], f = C.forros[s.forro] || {};
  const canais = f.separado ? 2 : 1;
  return (!m.trilho || m.trilho === t.tipo) && t.canais >= canais;
}
function escolherTrilho(s){
  if (trilhoOk(s.trilho, s)) return null;
  const atual = C.trilhos[s.trilho] || {};
  const cand = Object.keys(C.trilhos).filter(k => trilhoOk(k, s)).sort((a, b) => {
    const A = C.trilhos[a], B = C.trilhos[b];
    return ((A.tipo !== atual.tipo) - (B.tipo !== atual.tipo)) || (A.canais - B.canais) || ((A.preco || 0) - (B.preco || 0));
  });
  if (!cand.length) return null;
  const antes = s.trilho; s.trilho = cand[0];
  return antes;
}

function metros(cw, ch, fator, rolo){
  const larg = cw * fator + C.bainhasLaterais;
  if (rolo >= 2.5 && ch + 0.20 <= rolo) return {m: up10(larg), emenda: false, panos: 1};
  const util = rolo - 0.05, panos = Math.max(1, Math.ceil(larg / util));
  return {m: up10(panos * (ch + C.cabecoteEBarra)), emenda: panos > 1, panos, vertical: true};
}

function calcular(s){
  const r = {avisos: [], linhas: []};
  const W = med(s.W), H = med(s.H); let jw = med(s.jw), jh = med(s.jh);
  if (!W || !H || !jw || !jh) { r.ok = false; r.motivo = "Preencha as medidas da parede e da janela para ver o desenho."; return r; }
  if (W > MAX_L || jw > MAX_L || H > MAX_A || jh > MAX_A) { r.ok = false; r.motivo = "Alguma medida está grande demais. Use metros, por exemplo 3,20."; return r; }
  if (Math.min(W, H, jw, jh) < MIN) { r.ok = false; r.motivo = "Alguma medida está pequena demais. Use metros, por exemplo 3,20."; return r; }
  if ([s.W, s.H, s.jw, s.jh].some(v => num(v) >= 30)) r.avisos.push({t:"Convertemos as medidas para metros. Confira no desenho."});
  if (W > 20 || H > 8) r.avisos.push({e:1, t:"Confira as medidas: elas devem estar em metros (ex.: 3,20)."});
  if (jw > W){ r.avisos.push({e:1, t:"A janela está mais larga que a parede. Usamos a largura da parede."}); jw = W; }
  if (jh > H){ r.avisos.push({e:1, t:"A janela está mais alta que a parede. Usamos a altura da parede."}); jh = H; }
  const mod = C.modelos[s.modelo], tec = C.tecidos[s.tecido], forro = C.forros[s.forro], tr = C.trilhos[s.trilho], barra = C.barras[s.barra];
  const cw = s.cob === "parede" ? W : Math.min(W, jw + 2 * C.sobraLateral);
  const peit = Math.max(0, Math.min(C.peitoril, H - jh - 0.30));
  const winTop = H - peit - jh;
  let top, ch;
  if (s.alt === "chao"){ top = 0; ch = H - C.folgaChao; }
  else { top = Math.max(0, winTop - C.sobraVertical); ch = Math.min(H - top - C.folgaChao, jh + 2 * C.sobraVertical); }
  const qtd = clampQ(s.qtd), mostrar = !!C.mostrarPrecos, P = v => v || 0;

  const mt = metros(cw, ch, mod.fator, tec.rolo);
  r.linhas.push({n: `Tecido ${tec.nome}`, d: `${fm(mt.m)} × ${brl(P(tec.preco))}/m`, v: mt.m * P(tec.preco)});
  if (mt.vertical && tec.rolo < 2.5) r.avisos.push({t:`${tec.nome} vem em rolo de ${fm(tec.rolo)}: a cortina leva ${mt.panos} panos com emendas verticais (normal nesse tecido).`});
  else if (mt.vertical) r.avisos.push({t:`A altura de ${fm(ch)} passa da largura do rolo (${fm(tec.rolo)}): vai precisar de emendas e o valor pode mudar.`});

  let camadas = 1, mf = null;
  if (forro && forro.tecido){
    mf = metros(cw, ch, mod.fator, forro.tecido.rolo);
    r.linhas.push({n: forro.separado ? "Cortina blackout (2ª camada)" : forro.nome, d: `${fm(mf.m)} × ${brl(P(forro.tecido.preco))}/m`, v: mf.m * P(forro.tecido.preco)});
    if (forro.separado) camadas = 2;
    else r.linhas.push({n: "Costura do forro", d: `${fm(cw)} × ${brl(P(forro.confeccao))}/m`, v: cw * P(forro.confeccao)});
  }
  r.linhas.push({n: `Confecção ${mod.nome}`, d: `${fm(cw)}${camadas > 1 ? " × 2 cortinas" : ""} × ${brl(P(mod.preco))}/m`, v: cw * P(mod.preco) * camadas});
  if (barra.preco) r.linhas.push({n: `Barra ${barra.nome}`, d: `${fm(up10(cw * mod.fator))} × ${brl(P(barra.preco))}/m`, v: up10(cw * mod.fator) * P(barra.preco)});
  const trM = up10(cw);
  r.linhas.push({n: tr.nome, d: `${fm(trM)} × ${brl(P(tr.preco))}/m`, v: trM * P(tr.preco)});
  r.resumo = [
    ["Modelo", `${mod.nome} · abertura ${s.abertura}`],
    ["Tecido", `${tec.nome} · ${C.cores[s.cor].nome}`, fm(mt.m)],
    ["Forro", forro && forro.tecido ? forro.nome : "Sem forro", mf ? fm(mf.m) : ""],
    ["Barra", barra.nome],
    ["Trilho", `${tr.nome} · ${s.fixacao === "teto" ? "no teto" : "na parede"}`, fm(trM)]
  ];
  if (qtd > 1) r.resumo.push(["Quantidade", `${qtd} cortinas iguais`]);

  if (s.cob === "janela" && cw >= W - 0.001) r.avisos.push({t:"Com a sobra lateral, a cortina já ocupa a parede inteira."});
  if (/quarto/i.test(s.ambiente || "") && tec.tipo !== "veludo" && s.tecido !== "blackout-70" && (!forro || !forro.tecido))
    r.avisos.push({dica:1, t:"Dica para quarto: um forro blackout ou um blackout separado ajuda a escurecer para dormir."});

  const unit = r.linhas.reduce((a, l) => a + l.v, 0);
  Object.assign(r, {ok: true, W, H, jw, jh, cw, ch, top, winTop, peit, qtd, unit, total: unit * qtd, mostrar,
    metros: mt.m, metrosForro: mf ? mf.m : 0, trilhoM: trM, mod, tec, forro, tr, barra});
  return r;
}

function resumoTexto(s, r){
  const L = [
    `Ambiente: ${s.ambiente || "-"}`,
    `Parede: ${fm(r.W)} × ${fm(r.H)} · Janela: ${fm(r.jw)} × ${fm(r.jh)}`,
    `Modelo: ${r.mod.nome}, ${s.cob === "parede" ? "parede inteira" : "janela + sobra"}, ${s.alt === "chao" ? "teto ao chão" : "só a janela"}, abertura ${s.abertura}`,
    `Cortina: ${fm(r.cw)} × ${fm(r.ch)}`,
    `Tecido: ${r.tec.nome} (${C.cores[s.cor].nome}) · cerca de ${fm(r.metros)}`,
    `Forro: ${r.forro.nome}${r.metrosForro ? " · " + fm(r.metrosForro) : ""}`,
    `Barra: ${r.barra.nome}`,
    `${r.tr.nome} · ${fm(r.trilhoM)} · fixação ${s.fixacao === "parede" ? "na parede" : "no teto"}`
  ];
  return L;
}

/* ---------- estado <-> URL ---------- */
const AMBIENTES = ["Sala","Quarto","Quarto de bebê","Escritório","Cozinha","Varanda","Outro"];
const KEYS = ["W","H","jw","jh","modelo","cob","alt","abertura","tecido","forro","barra","trilho","fixacao","cor","qtd","ambiente"];
function lerURL(base){
  const s = Object.assign({}, base), q = new URLSearchParams(location.search);
  KEYS.forEach(k => { if (q.has(k)) s[k] = q.get(k).slice(0, 40); });
  // link antigo, cortado ou alterado: o que não existir volta para o padrão
  Object.entries({modelo:C.modelos, tecido:C.tecidos, forro:C.forros, barra:C.barras, trilho:C.trilhos, cor:C.cores}).forEach(([k, src]) => { if (!tem(src, s[k])) s[k] = base[k]; });
  Object.entries({cob:["janela","parede"], alt:["chao","janela"], abertura:["central","lateral"], fixacao:["teto","parede"], ambiente:AMBIENTES}).forEach(([k, ok]) => { if (!ok.includes(s[k])) s[k] = base[k]; });
  s.qtd = clampQ(s.qtd);
  // veio de um trilho ou varão ("Ver em cortina"): escolhe um modelo que usa ele, em vez de trocar o trilho
  if (q.has("trilho") && !q.has("modelo") && !trilhoOk(s.trilho, s)){
    const tipo = C.trilhos[s.trilho].tipo, ms = Object.keys(C.modelos);
    s.modelo = ms.find(k => C.modelos[k].trilho === tipo) || ms.find(k => !C.modelos[k].trilho) || s.modelo;
  }
  return s;
}
function qsDe(s){
  const q = new URLSearchParams();
  KEYS.forEach(k => { const v = s[k]; if (String(v) !== String(C.padrao[k])) q.set(k, typeof v === "boolean" ? (v ? "1" : "0") : v); });
  const qs = q.toString();
  return qs ? "?" + qs : "";
}
const linkSim = s => location.protocol === "file:" ? "" : new URL(MT.root + "orcamento.html" + qsDe(s), location.href).href;

/* ---------- desenho ---------- */
function shade(hex, amt){
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = n >> 8 & 255, b = n & 255;
  const f = v => Math.max(0, Math.min(255, Math.round(amt < 0 ? v * (1 + amt) : v + (255 - v) * amt)));
  return "#" + [f(r), f(g), f(b)].map(v => v.toString(16).padStart(2, "0")).join("");
}
let uid = 0;
function desenhar(s, r, abertura){
  const id = "s" + (++uid);
  const S = 100, W = r.W * S, H = r.H * S, fl = Math.max(26, H * .11);
  const fs = Math.max(W, H) / 26, pl = fs * 3.2, pr = fs * 1.2, pt = fs * 1.2, pb = fl + fs * 6.2;
  const cw = r.cw * S, x0 = (W - cw) / 2, top = r.top * S, ch = r.ch * S;
  const ww = r.jw * S, wh = r.jh * S, wx = (W - ww) / 2, wy = r.winTop * S;
  const cor = C.cores[s.cor].hex, escuro = shade(cor, -.28), claro = shade(cor, .35);
  const tipo = r.tec.tipo, mod = s.modelo;
  const dob = {wave: 13, macho: 10, americana: 8, ilhos: 15}[mod] || 11;
  const sharp = mod === "macho" || mod === "americana";
  const opac = Math.max(r.tec.opac, r.forro && !r.forro.separado && r.forro.opac ? r.forro.opac : 0);
  const sw = fs * .1;
  const open = Math.max(0, Math.min(1, abertura));
  const isVarao = r.tr.tipo === "varao";
  const railY = s.fixacao === "teto" ? Math.max(0, top) : Math.max(0, top);
  const rodH = isVarao ? fs * .45 : fs * .32;
  const cTop = railY + (isVarao ? fs * .3 : rodH * .6);
  const cBot = top + ch;

  // painéis conforme abertura
  const paineis = [];
  if (s.abertura === "central"){
    const pw = Math.max(cw * .12, (cw / 2) * (1 - open * .78));
    paineis.push([x0, pw], [x0 + cw - pw, pw]);
  } else {
    const pw = Math.max(cw * .16, cw * (1 - open * .82));
    paineis.push([x0, pw]);
  }
  const panelPath = (x, w) => {
    const n = Math.max(2, Math.round(w / dob)), amp = mod === "wave" ? fs * .35 : fs * .14;
    let d = `M${x},${cTop} L${x + w},${cTop} L${x + w},${cBot - amp}`;
    for (let i = n; i > 0; i--){
      const xa = x + w * i / n, xb = x + w * (i - 1) / n, xm = (xa + xb) / 2;
      d += sharp ? ` L${xm},${cBot} L${xb},${cBot - amp}` : ` Q${xm},${cBot + amp} ${xb},${cBot - amp}`;
    }
    return d + " Z";
  };

  const foldStops = sharp
    ? `<stop offset="0" stop-color="#000" stop-opacity=".26"/><stop offset=".18" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset=".82" stop-color="#000" stop-opacity=".08"/><stop offset="1" stop-color="#000" stop-opacity=".26"/>`
    : `<stop offset="0" stop-color="#000" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity=".24"/><stop offset="1" stop-color="#000" stop-opacity=".22"/>`;

  let texture = "";
  if (tipo === "jacquard") texture = `<pattern id="${id}tx" width="22" height="30" patternUnits="userSpaceOnUse"><path d="M11 3c4 5 4 9 0 12-4-3-4-7 0-12zm0 12c4 5 4 9 0 12-4-3-4-7 0-12zM0 15c3 0 5 2 5 5M22 15c-3 0-5 2-5 5" fill="none" stroke="${escuro}" stroke-opacity=".45" stroke-width=".9"/></pattern>`;
  else if (tipo === "bordado") texture = `<pattern id="${id}tx" width="26" height="26" patternUnits="userSpaceOnUse"><g fill="none" stroke="${shade(cor,-.3)}" stroke-opacity=".35" stroke-width=".7"><circle cx="8" cy="8" r="2.2"/><path d="M8 10.5c0 4 3 6 7 6M15 16.5c2-1 3-3 2-5"/><circle cx="20" cy="21" r="1.4"/></g></pattern>`;
  else if (tipo === "listrado") texture = `<pattern id="${id}tx" width="7" height="10" patternUnits="userSpaceOnUse"><rect width="1.4" height="10" fill="${escuro}" fill-opacity=".28"/></pattern>`;
  else if (tipo === "voil") texture = `<pattern id="${id}tx" width="2.4" height="10" patternUnits="userSpaceOnUse"><rect width=".5" height="10" fill="${escuro}" fill-opacity=".12"/></pattern>`;
  const hasTx = !!texture;
  const linenNoise = tipo === "linho" || tipo === "liso" || tipo === "veludo";

  let o = `<svg viewBox="${-pl} ${-pt} ${W + pl + pr} ${H + pt + pb}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Desenho da cortina ${esc(r.mod.nome)} em ${esc(r.tec.nome)} ${esc(C.cores[s.cor].nome)}, ${fm(r.cw)} por ${fm(r.ch)}" font-family="Libre Franklin,system-ui,sans-serif">
<defs>
 <linearGradient id="${id}wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3eee6"/><stop offset="1" stop-color="#ebe4d9"/></linearGradient>
 <linearGradient id="${id}sky" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#bfdff3"/><stop offset=".6" stop-color="#e3f1fa"/><stop offset="1" stop-color="#f6fbfe"/></linearGradient>
 <linearGradient id="${id}floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b98d62"/><stop offset="1" stop-color="#9c7248"/></linearGradient>
 <linearGradient id="${id}fold">${foldStops}</linearGradient>
 <pattern id="${id}folds" width="${dob}" height="10" patternUnits="userSpaceOnUse" x="${x0}"><rect width="${dob}" height="10" fill="url(#${id}fold)"/></pattern>
 ${texture}
 <linearGradient id="${id}sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="${tipo === "veludo" ? .22 : .1}"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".12"/></linearGradient>
 <filter id="${id}noise" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="${tipo === "veludo" ? .35 : .85}" numOctaves="2" seed="3"/><feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 ${tipo === "linho" ? .22 : .1} 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
 <filter id="${id}sh" x="-20%" y="-5%" width="140%" height="115%"><feDropShadow dx="0" dy="${fs * .2}" stdDeviation="${fs * .35}" flood-color="#000" flood-opacity=".18"/></filter>
 <clipPath id="${id}clip">${paineis.map(([x, w]) => `<path d="${panelPath(x, w)}"/>`).join("")}</clipPath>
</defs>
<rect x="0" y="0" width="${W}" height="${H}" fill="url(#${id}wall)"/>
<rect x="0" y="${H}" width="${W}" height="${fl}" fill="url(#${id}floor)"/>
<clipPath id="${id}fc"><rect x="0" y="${H}" width="${W}" height="${fl}"/></clipPath><g clip-path="url(#${id}fc)" stroke="#8a6440" stroke-opacity=".3" stroke-width="${sw}">${Array.from({length: Math.ceil(W / 55) + 2}, (_, i) => `<line x1="${i * 55}" y1="${H}" x2="${i * 55 - fl * .9}" y2="${H + fl}"/>`).join("")}<line x1="0" y1="${H + fl * .5}" x2="${W}" y2="${H + fl * .5}"/></g>
<rect x="0" y="${H - fs * .55}" width="${W}" height="${fs * .55}" fill="#fff" stroke="#ddd5c8" stroke-width="${sw}"/>
<g>
 <rect x="${wx - fs * .35}" y="${wy - fs * .35}" width="${ww + fs * .7}" height="${wh + fs * .7}" rx="${fs * .1}" fill="#fff" stroke="#d6cfc4" stroke-width="${sw}"/>
 <rect x="${wx}" y="${wy}" width="${ww}" height="${wh}" fill="url(#${id}sky)"/>
 <path d="M${wx + ww * .1},${wy + wh} L${wx + ww * .55},${wy} L${wx + ww * .7},${wy} L${wx + ww * .25},${wy + wh} Z" fill="#fff" fill-opacity=".35"/>
 <line x1="${wx + ww / 2}" y1="${wy}" x2="${wx + ww / 2}" y2="${wy + wh}" stroke="#fff" stroke-width="${fs * .3}"/>
 ${r.peit > 0.05 ? `<rect x="${wx - fs * .7}" y="${wy + wh + fs * .3}" width="${ww + fs * 1.4}" height="${fs * .35}" fill="#fff" stroke="#d6cfc4" stroke-width="${sw}"/>` : ""}
</g>`;

  // camada de trás (blackout separado)
  if (r.forro && r.forro.separado){
    const bcor = shade(cor, -.08), bp = [];
    if (s.abertura === "central"){ const pw = Math.max(cw * .1, (cw / 2) * (1 - Math.min(1, open * 1.15) * .85)); bp.push([x0, pw], [x0 + cw - pw, pw]); }
    else { const pw = Math.max(cw * .14, cw * (1 - Math.min(1, open * 1.15) * .86)); bp.push([x0, pw]); }
    o += `<g filter="url(#${id}sh)">${bp.map(([x, w]) => `<rect x="${x}" y="${cTop + fs * .25}" width="${w}" height="${cBot - cTop - fs * .2}" fill="${bcor}"/><rect x="${x}" y="${cTop + fs * .25}" width="${w}" height="${cBot - cTop - fs * .2}" fill="url(#${id}folds)" opacity=".8"/>`).join("")}</g>`;
  }

  // cortina principal
  o += `<g filter="url(#${id}sh)">${paineis.map(([x, w]) => `<path d="${panelPath(x, w)}" fill="${cor}" fill-opacity="${opac}" stroke="${escuro}" stroke-opacity=".25" stroke-width="${sw * .6}"/>`).join("")}</g>
<g clip-path="url(#${id}clip)">
 <rect x="${x0 - 2}" y="${cTop}" width="${cw + 4}" height="${cBot - cTop + fs}" fill="url(#${id}folds)" opacity="${.55 + opac * .45}"/>
 ${hasTx ? `<rect x="${x0 - 2}" y="${cTop}" width="${cw + 4}" height="${cBot - cTop + fs}" fill="url(#${id}tx)"/>` : ""}
 ${linenNoise ? `<rect x="${x0 - 2}" y="${cTop}" width="${cw + 4}" height="${cBot - cTop + fs}" fill="${claro}" filter="url(#${id}noise)"/>` : ""}
 <rect x="${x0 - 2}" y="${cTop}" width="${cw + 4}" height="${cBot - cTop + fs}" fill="url(#${id}sheen)"/>
 ${s.barra !== "simples" ? `<rect x="${x0 - 2}" y="${cBot - fs * (s.barra === "soutache-especial" ? 1.6 : 1.1)}" width="${cw + 4}" height="${fs * .14}" fill="${escuro}" fill-opacity=".55"/>` : ""}
</g>`;

  // trilho / varão
  if (isVarao){
    const y = railY + rodH * .7, r0 = rodH * .95;
    o += `<g><line x1="${x0 - r0 * 1.6}" y1="${y}" x2="${x0 + cw + r0 * 1.6}" y2="${y}" stroke="#3f3a36" stroke-width="${rodH * .5}" stroke-linecap="round"/>
<circle cx="${x0 - r0 * 1.6}" cy="${y}" r="${r0}" fill="#3f3a36"/><circle cx="${x0 + cw + r0 * 1.6}" cy="${y}" r="${r0}" fill="#3f3a36"/>
${s.modelo === "ilhos" ? paineis.map(([x, w]) => { const n = Math.max(2, Math.round(w / dob)); return Array.from({length: n + 1}, (_, i) => `<circle cx="${x + w * i / n}" cy="${y + rodH * .1}" r="${rodH * .32}" fill="none" stroke="#8c857d" stroke-width="${sw * 1.4}"/>`).join(""); }).join("") : ""}</g>`;
  } else {
    o += `<rect x="${x0 - fs * .15}" y="${railY}" width="${cw + fs * .3}" height="${rodH}" rx="${rodH * .3}" fill="#e9e6e1" stroke="#b9b3ab" stroke-width="${sw}"/>`;
  }

  // cotas
  const red = "#dc1f27", gray = "#6c6d70";
  const dim = (x1, x2, y, txt, c) => `<g stroke="${c}" stroke-width="${sw * 1.2}"><line x1="${x1}" y1="${y}" x2="${x2}" y2="${y}"/><line x1="${x1}" y1="${y - fs * .35}" x2="${x1}" y2="${y + fs * .35}"/><line x1="${x2}" y1="${y - fs * .35}" x2="${x2}" y2="${y + fs * .35}"/></g><text x="${(x1 + x2) / 2}" y="${y + fs * 1.35}" font-size="${fs}" text-anchor="middle" fill="${c}" font-weight="600">${txt}</text>`;
  o += dim(x0, x0 + cw, H + fl + fs * 1.3, `Cortina ${fm(r.cw)} × ${fm(r.ch)}`, red);
  o += dim(0, W, H + fl + fs * 4.2, `Parede ${fm(r.W)}`, gray);
  o += `<g stroke="${gray}" stroke-width="${sw * 1.2}"><line x1="${-fs * 1.4}" y1="0" x2="${-fs * 1.4}" y2="${H}"/><line x1="${-fs * 1.75}" y1="0" x2="${-fs * 1.05}" y2="0"/><line x1="${-fs * 1.75}" y1="${H}" x2="${-fs * 1.05}" y2="${H}"/></g><text transform="translate(${-fs * 2.05} ${H / 2}) rotate(-90)" font-size="${fs}" text-anchor="middle" fill="${gray}" font-weight="600">${fm(r.H)}</text>`;
  return o + "</svg>";
}

/* ---------- interface completa ---------- */
const ILU = {
  "forro:nenhum": '<svg viewBox="0 0 120 90"><path d="M30 10h60v70H30z" fill="#efe7d7" stroke="#d6c9b2"/><path d="M40 10v70M50 10v70M60 10v70M70 10v70M80 10v70" stroke="#d6c9b2"/></svg>',
  "barra:simples": '<svg viewBox="0 0 120 90"><path d="M20 10h80v60H20z" fill="#efe7d7"/><path d="M20 62h80" stroke="#cbbca3" stroke-width="2"/><path d="M20 70h80" stroke="#b9a98d" stroke-width="2"/></svg>'
};
function optCard(name, val, o, extra = {}){
  const ilu = ILU[name + ":" + val];
  const img = extra.img ? `<span class="opt__img${extra.contain ? " opt__img--contain" : ""}"><img src="${IMG(extra.img)}" alt="" loading="lazy" decoding="async"></span>` : (ilu ? `<span class="opt__img opt__img--ilu">${ilu}</span>` : "");
  return `<label class="opt"><input type="radio" name="${name}" value="${val}"><span class="opt__box">${img}<span class="opt__txt"><b>${esc(o.nome)}</b>${extra.sub ? `<small>${extra.sub}</small>` : ""}${extra.pr ? `<span class="pr">${extra.pr}</span>` : ""}</span><span class="opt__check">${ICON_OK}</span></span></label>`;
}
function seg(name, obj){
  return `<div class="seg">${Object.entries(obj).map(([k, o]) => `<label class="opt"><input type="radio" name="${name}" value="${k}"><span class="opt__box"><b>${o.nome}</b>${o.desc ? `<small>${o.desc}</small>` : ""}</span></label>`).join("")}</div>`;
}
const meter = (lbl, v) => v ? `<span class="meter"><span>${lbl}</span><i>${[1,2,3,4,5].map(i => `<b class="${i <= v ? "on" : ""}"></b>`).join("")}</i></span>` : "";

function montar(root){
  const mostrar = C.mostrarPrecos;
  const pr = v => mostrar && v ? `${brl(v)}/m` : "";
  const T = MT.simImgs || {};
  const steps = [
    {n:1, t:"Ambiente e medidas", body:`
      <p class="sstep__hint">Meça a parede de canto a canto e do chão ao teto. <a href="${MT.root}como-medir.html" class="red">Como medir certo</a></p>
      <label class="field" style="margin-bottom:12px"><span>Ambiente</span><span class="input"><select name="ambiente">${AMBIENTES.map(a => `<option>${a}</option>`).join("")}</select></span></label>
      <div class="sgrid">
        <label class="field"><span>Largura da parede</span><span class="input input--unit" data-unit="m"><input name="W" inputmode="decimal" autocomplete="off"></span></label>
        <label class="field"><span>Altura (chão ao teto)</span><span class="input input--unit" data-unit="m"><input name="H" inputmode="decimal" autocomplete="off"></span></label>
      </div>
      <div class="slabel">Janela</div>
      <div class="chips-sm" data-presets>${[["1,00","1,00"],["1,20","1,00"],["1,50","1,20"],["2,00","1,20"],["2,00","2,10","Porta-janela "]].map(([w, h, p = ""]) => `<button type="button" class="chip" data-w="${w}" data-h="${h}">${p}${w} × ${h}</button>`).join("")}</div>
      <div class="sgrid">
        <label class="field"><span>Largura da janela</span><span class="input input--unit" data-unit="m"><input name="jw" inputmode="decimal" autocomplete="off"></span></label>
        <label class="field"><span>Altura da janela</span><span class="input input--unit" data-unit="m"><input name="jh" inputmode="decimal" autocomplete="off"></span></label>
      </div>`},
    {n:2, t:"Modelo e caimento", body:`
      <div class="opts" style="--omin:150px">${Object.entries(C.modelos).map(([k, o]) => optCard("modelo", k, o, {img:o.img, sub:o.desc, pr: mostrar ? `confecção ${brl(o.preco)}/m` : "", contain: k === "ilhos"})).join("")}</div>
      <div class="slabel">Cobrir</div>${seg("cob", {janela:{nome:"Janela + sobra", desc:"20 cm de cada lado"}, parede:{nome:"Parede inteira", desc:"De canto a canto"}})}
      <div class="slabel">Altura</div>${seg("alt", {chao:{nome:"Teto ao chão", desc:"Mais elegante"}, janela:{nome:"Só a janela", desc:"20 cm acima e abaixo"}})}
      <div class="slabel">Abertura</div>${seg("abertura", {central:{nome:"Central", desc:"Duas folhas"}, lateral:{nome:"Lateral", desc:"Uma folha"}})}`},
    {n:3, t:"Tecido e cor", body:`
      <p class="sstep__hint">Todos os tecidos são da nossa loja. Não sabe qual escolher? <a href="${MT.root}tecidos.html#guia" class="red">Veja o guia de luz</a>.</p>
      <div class="opts" style="--omin:150px">${Object.entries(C.tecidos).map(([k, o]) => { const p = T[k] || {}; return optCard("tecido", k, o, {img:p.img, sub: meter("Luz", p.luz) + meter("Privacidade", p.privacidade), pr: pr(o.preco)}); }).join("")}</div>
      <div class="slabel">Cor (para o desenho)</div>
      <div class="swatches">${Object.entries(C.cores).map(([k, o]) => `<label class="opt" title="${o.nome}"><input type="radio" name="cor" value="${k}" aria-label="${o.nome}"><span class="opt__box" style="background:${o.hex}"></span></label>`).join("")}</div>
      <p class="sstep__hint" style="margin:10px 0 0">As cores reais variam por tecido. Confirme na loja ou peça fotos pelo WhatsApp.</p>`},
    {n:4, t:"Forro e barra", body:`
      <div class="opts opts--2">${Object.entries(C.forros).map(([k, o]) => optCard("forro", k, o, {img:(T["forro:" + k] || {}).img, sub:o.desc, pr: o.tecido ? pr(o.tecido.preco) : ""})).join("")}</div>
      <div class="slabel">Acabamento da barra</div>
      <div class="opts">${Object.entries(C.barras).map(([k, o]) => optCard("barra", k, o, {img:o.img, pr: o.preco ? pr(o.preco) : (mostrar ? "incluso" : "")})).join("")}</div>`},
    {n:5, t:"Trilho ou varão", body:`
      <div class="opts">${Object.entries(C.trilhos).map(([k, o]) => optCard("trilho", k, o, {img:o.img, contain:true, sub: o.canais > 1 ? `${o.canais} cortinas` : "1 cortina", pr: pr(o.preco)})).join("")}</div>
      <p class="sim__hint" data-hint></p>
      <div class="slabel">Fixação</div>${seg("fixacao", {teto:{nome:"No teto"}, parede:{nome:"Na parede"}})}`},
    {n:6, t:"Quantidade", body:`
      <div style="display:grid;gap:14px">
        <div class="field"><span>Quantas cortinas iguais a esta?</span><div class="qty"><button type="button" data-q="-1" aria-label="Menos">−</button><input name="qtd" inputmode="numeric" aria-label="Quantidade"><button type="button" data-q="1" aria-label="Mais">+</button></div></div>
      </div>`}
  ];
  root.innerHTML = `
  <div class="sim">
    <form class="sim__form" autocomplete="off" onsubmit="return false">
      ${steps.map((st, i) => `<details class="sstep" data-step="${st.n}"${i === 0 ? " open" : ""}><summary><span class="n">${st.n}</span><span><b>${st.t}</b><small data-sum="${st.n}"></small></span></summary><div class="sstep__body">${st.body}${st.n < 6 ? `<button type="button" class="btn btn--dark btn--sm" data-next style="margin-top:16px">Continuar</button>` : ""}</div></details>`).join("")}
    </form>
    <aside class="sim__aside"><div class="sim__sticky">
      <div class="print-only" data-print-info></div>
      <div class="preview"><div data-svg></div>
        <div class="preview__ctl"><span>Fechada</span><input type="range" min="0" max="100" value="35" data-open aria-label="Abrir ou fechar a cortina no desenho"><span>Aberta</span></div>
      </div>
      <div class="dims"><div><b data-o="cw">–</b><small>largura</small></div><div><b data-o="ch">–</b><small>altura</small></div><div><b data-o="m">–</b><small>de tecido (aprox.)</small></div></div>
      ${mostrar ? `<table class="lines"><tbody data-lines></tbody></table>
      <div class="total"><span data-o="tl">Estimativa</span><b data-o="total">–</b></div>` : ""}
      <div class="alerts" data-alerts role="status"></div>
      <div class="sim__actions">
        <a class="btn btn--wa" data-wa target="_blank" rel="noopener"><svg viewBox="0 0 24 24" fill="currentColor"><use href="#i-wa"/></svg> Enviar para a loja pelo WhatsApp</a>
        <button type="button" class="btn btn--ghost" data-add><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg> Adicionar à minha lista</button>
        <div class="sim__links"><button type="button" class="red" data-copy>Copiar link</button><button type="button" class="red" data-print>Imprimir resumo</button></div>
      </div>
      ${mostrar ? "" : `<h2 class="sim__h">Resumo da sua cortina</h2><table class="lines lines--resumo"><tbody data-lines></tbody></table>`}
      <p class="sim__note">Sem compromisso. Quem atender confere as medidas com você e passa valores e prazo pelo WhatsApp. Use a lista para juntar várias cortinas e produtos num pedido só.</p>
    </div></aside>
  </div>
  <div class="sim__bar" data-bar><div><small>Sua cortina</small><b data-o="bar">–</b></div><a class="btn btn--wa btn--sm" data-wa target="_blank" rel="noopener">Enviar no WhatsApp</a></div>`;

  const form = root.querySelector("form");
  const s = lerURL(C.padrao);
  let abertura = .35;

  // preencher
  KEYS.forEach(k => {
    const els = form.querySelectorAll(`[name="${k}"]`);
    els.forEach(el => {
      if (el.type === "radio") el.checked = el.value === String(s[k]);
      else if (el.type === "checkbox") el.checked = !!s[k];
      else el.value = s[k];
    });
  });

  const $ = sel => root.querySelector(sel);
  const $$ = sel => root.querySelectorAll(sel);

  function bloquearTrilhos(){
    const mod = C.modelos[s.modelo], f = C.forros[s.forro] || {}, motivos = [];
    form.querySelectorAll('input[name="trilho"]').forEach(el => { el.disabled = !trilhoOk(el.value, s); });
    if (mod.trilho === "suico") motivos.push(`${mod.nome} usa trilho suíço`);
    if (mod.trilho === "varao") motivos.push(`${mod.nome} usa varão`);
    if (f.separado) motivos.push("blackout separado precisa de 2 canais");
    $("[data-hint]").textContent = motivos.length ? motivos.join(" · ") + "." : "";
  }

  function render(){
    const troca = escolherTrilho(s);
    if (troca){ form.querySelector(`input[name="trilho"][value="${s.trilho}"]`).checked = true; }
    bloquearTrilhos();
    const r = calcular(s);
    if (troca && r.ok) r.avisos.unshift({t:`Trocamos para ${C.trilhos[s.trilho].nome} para combinar com o modelo e o forro.`});

    // resumos das etapas
    const sum = {
      1: r.ok ? `${s.ambiente} · parede ${fm(r.W)} × ${fm(r.H)} · janela ${fm(r.jw)} × ${fm(r.jh)}` : "Confira as medidas",
      2: `${C.modelos[s.modelo].nome} · ${s.cob === "parede" ? "parede inteira" : "janela + sobra"} · ${s.alt === "chao" ? "teto ao chão" : "só a janela"}`,
      3: `${C.tecidos[s.tecido].nome} · ${C.cores[s.cor].nome}`,
      4: `${C.forros[s.forro].nome} · barra ${C.barras[s.barra].nome.toLowerCase()}`,
      5: `${C.trilhos[s.trilho].nome} · ${s.fixacao === "parede" ? "na parede" : "no teto"}`,
      6: `${clampQ(s.qtd)} cortina${clampQ(s.qtd) > 1 ? "s" : ""}`
    };
    Object.entries(sum).forEach(([k, v]) => { const el = $(`[data-sum="${k}"]`); if (el) el.textContent = v; });
    ["W","H","jw","jh"].forEach(k => form.querySelector(`[name="${k}"]`).setAttribute("aria-invalid", med(s[k]) >= MIN && med(s[k]) <= (k === "H" || k === "jh" ? MAX_A : MAX_L) ? "false" : "true"));

    if (!r.ok){
      $("[data-svg]").innerHTML = `<div style="aspect-ratio:4/3;display:grid;place-items:center;color:var(--muted);padding:20px;text-align:center">${esc(r.motivo)}</div>`;
      ["cw","ch","m","total","bar"].forEach(k => { const el = $(`[data-o="${k}"]`); if (el) el.textContent = "–"; });
      root.querySelectorAll("[data-wa]").forEach(a => a.href = MT.wa("Olá, Mil Tecidos! Quero ajuda para montar uma cortina."));
      $("[data-lines]").innerHTML = ""; $("[data-alerts]").innerHTML = ""; $("[data-print-info]").innerHTML = "";
      root._r = null; return;
    }
    $("[data-svg]").innerHTML = desenhar(s, r, abertura);
    $("[data-print-info]").innerHTML = `<b>${esc(MT.loja.nome)} · simulação de cortina</b><br>${esc(MT.loja.endereco)} · WhatsApp ${esc(MT.loja.whatsappExibicao)}<br>Ambiente: ${esc(s.ambiente)} · Parede ${fm(r.W)} × ${fm(r.H)} · Janela ${fm(r.jw)} × ${fm(r.jh)}`;
    $('[data-o="cw"]').textContent = fm(r.cw);
    $('[data-o="ch"]').textContent = fm(r.ch);
    $('[data-o="m"]').textContent = fm(r.metros + r.metrosForro);
    if (r.mostrar){
      $("[data-lines]").innerHTML = r.linhas.map(l => `<tr><td>${esc(l.n)}<small>${l.d}</small></td><td>${brl(l.v)}</td></tr>`).join("")
        + (r.qtd > 1 ? `<tr><td>Por cortina<small>× ${r.qtd} cortinas iguais</small></td><td>${brl(r.unit)}</td></tr>` : "");
      $('[data-o="tl"]').textContent = r.qtd > 1 ? `Estimativa (${r.qtd} cortinas)` : "Estimativa";
      $('[data-o="total"]').textContent = brl(r.total);
    } else {
      $("[data-lines]").innerHTML = r.resumo.map(([a, b, c]) => `<tr><td><small>${esc(a)}</small>${esc(b)}</td><td>${c ? esc(c) : ""}</td></tr>`).join("");
    }
    $('[data-o="bar"]').textContent = `${fm(r.cw)} × ${fm(r.ch)}`;
    $("[data-alerts]").innerHTML = r.avisos.map(a => `<p class="${a.e ? "err" : ""}">${esc(a.t)}</p>`).join("");
    const msg = MT.wa(mensagem(s, r));
    root.querySelectorAll("[data-wa]").forEach(a => a.href = msg);
    root._r = r;
    if (root.dataset.url === "1") try { history.replaceState(null, "", location.pathname + qsDe(s) + location.hash); } catch(e){}
  }

  function mensagem(s, r){
    return ["Olá, Mil Tecidos! Fiz uma simulação de cortina no site:", "",
      ...resumoTexto(s, r).map(l => "- " + l),
      `- Quantidade: ${r.qtd}`,
      r.mostrar ? `- Estimativa do site: ${brl(r.total)}` : null,
      linkSim(s) ? "- Simulação: " + linkSim(s) : null,
      "", "Podem me passar valores e prazo?"].filter(x => x !== null).join("\n");
  }

  form.addEventListener("input", e => {
    const t = e.target; if (!t.name) return;
    if (t.type === "radio"){ if (t.checked) s[t.name] = t.value; }
    else if (t.type === "checkbox") s[t.name] = t.checked;
    else s[t.name] = t.value;
    render();
  });
  form.addEventListener("change", e => { if (e.target.name === "qtd"){ s.qtd = String(clampQ(s.qtd)); e.target.value = s.qtd; render(); } });
  form.addEventListener("click", e => {
    const p = e.target.closest("[data-w]");
    if (p){ s.jw = p.dataset.w; s.jh = p.dataset.h; form.jw.value = s.jw; form.jh.value = s.jh; render(); return; }
    const q = e.target.closest("[data-q]");
    if (q){ s.qtd = String(clampQ(clampQ(s.qtd) + +q.dataset.q)); form.qtd.value = s.qtd; render(); return; }
    const nx = e.target.closest("[data-next]");
    if (nx){ const d = nx.closest("details"), n = d.nextElementSibling; d.open = false; if (n){ n.open = true; n.scrollIntoView({behavior:"smooth", block:"start"}); } }
  });
  $("[data-open]").addEventListener("input", e => { abertura = e.target.value / 100; if (root._r) $("[data-svg]").innerHTML = desenhar(s, root._r, abertura); });

  root.querySelectorAll("[data-add]").forEach(b => b.addEventListener("click", () => {
    const r = root._r; if (!r){ MT.toast("Preencha as medidas primeiro."); return; }
    MT.quote.add({tipo:"cortina", id:"sim" + qsDe(Object.assign({}, s, {qtd: C.padrao.qtd})), nome:`Cortina ${r.mod.nome} · ${s.ambiente}`, img:(MT.simImgs[s.tecido] || {}).img || null,
      detalhes: resumoTexto(s, r), valor: r.mostrar ? r.unit : null, qtd: r.qtd, link: linkSim(Object.assign({}, s, {qtd: C.padrao.qtd}))});
  }));
  $("[data-copy]").addEventListener("click", async () =>
    MT.toast(await MT.copiar(linkSim(s) || location.href) ? "Link da simulação copiado." : "Não foi possível copiar. Copie o endereço da barra do navegador."));
  $("[data-print]").addEventListener("click", () => window.print());

  // barra fixa no celular quando o resumo sai da tela
  const bar = $("[data-bar]"), aside = $(".sim__aside");
  if ("IntersectionObserver" in window){
    let formIn = false, asideIn = false;
    const upd = () => bar.classList.toggle("is-on", formIn && !asideIn);
    new IntersectionObserver(([e]) => { formIn = e.isIntersecting; upd(); }).observe(form);
    new IntersectionObserver(([e]) => { asideIn = e.isIntersecting; upd(); }, {threshold: .15}).observe(aside);
  }
  root._set = o => {
    Object.assign(s, o);
    KEYS.forEach(k => form.querySelectorAll(`[name="${k}"]`).forEach(el => {
      if (el.type === "radio") el.checked = el.value === String(s[k]);
      else if (el.type === "checkbox") el.checked = !!s[k];
      else el.value = s[k];
    }));
    render();
  };

  render();
}

/* ---------- simulador rápido (hero) ---------- */
function rapido(el){
  const s = Object.assign({}, C.padrao);
  const out = el.querySelector("[data-qs-out]"), go = el.querySelector("[data-qs-go]");
  function upd(){
    s.W = el.querySelector('[name="qW"]').value; s.H = el.querySelector('[name="qH"]').value;
    s.tecido = el.querySelector('[name="qT"]').value;
    s.jw = String(Math.min(med(s.W) || 1.5, num(C.padrao.jw))).replace(".", ",");
    const r = calcular(Object.assign({}, s, {cob: "parede"}));
    out.textContent = r.ok ? (C.mostrarPrecos ? brl(r.unit) : "≈ " + fm(r.metros)) : "–";
    const q = new URLSearchParams({W: s.W, H: s.H, jw: s.jw, tecido: s.tecido, cob: "parede"});
    go.href = MT.root + "orcamento.html?" + q + "#simulador";
  }
  el.addEventListener("input", upd); upd();
  go.addEventListener("click", ev => {
    const full = document.querySelector("[data-simulador]");
    if (!full || !full._set) return;
    ev.preventDefault();
    full._set({W: s.W, H: s.H, jw: s.jw, tecido: s.tecido, cob: "parede"});
    const d = full.querySelector('[data-step="3"]'); if (d) d.open = true;
    document.getElementById("simulador").scrollIntoView({behavior: "smooth"});
  });
}

window.MTSim = {calcular, desenhar};
document.querySelectorAll("[data-simulador]").forEach(montar);
document.querySelectorAll("[data-qs]").forEach(rapido);
})();
