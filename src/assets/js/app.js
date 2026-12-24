/* Mil Tecidos · comportamento do site (sem dependências) */
(function(){
"use strict";
const MT = window.MT = window.MT || {};
const L = MT.loja || {};
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const brl = v => v.toLocaleString("pt-BR", {style:"currency", currency:"BRL"});
// sem acento, minúsculo e com "28 mm" igual a "28mm"
const norm = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/(\d)\s+(mm|cm)\b/g, "$1$2").trim();
// cada palavra digitada precisa aparecer; se nada for achado, tenta no singular (voils = voil)
const palavras = q => norm(q).split(/\s+/).filter(Boolean);
const singular = ps => ps.map(p => p.length > 3 && p.endsWith("s") ? p.slice(0, -1) : p);

MT.wa = msg => `https://wa.me/${L.whatsapp}?text=${encodeURIComponent(msg)}`;
// abre o WhatsApp em outra aba; se o navegador bloquear (comum dentro do Instagram/Facebook), abre na mesma
MT.abrirWa = msg => {
  const url = MT.wa(msg), w = window.open(url, "_blank");
  if (w) { try { w.opener = null; } catch(e){} } else location.href = url;
};
const copiar = MT.copiar = async txt => {
  try { await navigator.clipboard.writeText(txt); return true; } catch(e){}
  const a = document.createElement("textarea"); a.value = txt; a.style.cssText = "position:fixed;opacity:0";
  (document.querySelector("dialog[open]") || document.body).appendChild(a); a.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch(e){} a.remove(); return ok;
};

/* ---------- avisos (toast) ---------- */
let tt;
MT.toast = (msg, acao) => {
  let t = $(".toast");
  if (!t){ t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status"); }
  // com uma gaveta aberta, o aviso precisa ficar dentro dela para aparecer na frente
  const pai = $("dialog[open]") || document.body; if (t.parentNode !== pai) pai.appendChild(t);
  t.innerHTML = esc(msg) + (acao ? ` <button type="button">${esc(acao.t)}</button>` : "");
  if (acao) t.querySelector("button").onclick = () => { acao.f(); t.classList.remove("is-on"); };
  t.classList.add("is-on"); clearTimeout(tt); tt = setTimeout(() => t.classList.remove("is-on"), 4200);
};

/* ---------- lista de orçamento (salva no navegador) ---------- */
const KEY = "mt-orcamento-v1";
const store = {
  get(){
    if (this._mem) return this._mem; // navegador não deixa salvar: vale só nesta página
    try { const v = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(v) ? v.filter(i => i && i.nome) : []; } catch(e){ return []; }
  },
  set(v){ try { localStorage.setItem(KEY, JSON.stringify(v)); this._mem = null; } catch(e){ this._mem = v; } }
};
// tecido é vendido a metro (aceita 2,5 e 1,25); o resto é por unidade
const aMetro = it => it.cat === "Tecidos";
function lerQtd(v, metro){
  let n = parseFloat(String(v).replace(",", ".")); if (!(n > 0)) n = 1;
  return metro ? Math.min(999, Math.max(.1, Math.round(n * 100) / 100)) : Math.min(999, Math.max(1, Math.floor(n)));
}
const passo = (q, d) => d < 0 && q + d < 1 ? Math.min(q, 1) : q + d; // o botão de menos para em 1
const fmtQtd = n => Number(n || 1).toLocaleString("pt-BR");
const LIMITE = 6500; // tamanho do texto no link: acima disso o pedido vai copiado para colar
MT.quote = {
  list: () => store.get(),
  add(item){
    const l = store.get(), ex = l.find(i => i.id === item.id);
    if (ex) ex.qtd = lerQtd((ex.qtd || 1) + (item.qtd || 1), aMetro(ex)); else l.push(Object.assign({qtd: 1}, item));
    store.set(l); sync();
    MT.toast(`${item.nome} entrou no seu orçamento.`, {t: "Ver lista", f: abrirLista});
  },
  qty(i, d){ const l = store.get(); if (!l[i]) return; l[i].qtd = lerQtd(passo(l[i].qtd || 1, d), aMetro(l[i])); store.set(l); sync(); },
  rm(i){ const l = store.get(); l.splice(i, 1); store.set(l); sync(); },
  clear(){ store.set([]); sync(); },
  /* nivel 0: tudo · 1: sem link de produto · 2: sem links · 3: detalhes numa linha só */
  mensagem(extra = {}, nivel = 0){
    const l = store.get(); let total = 0, temValor = false;
    const linhas = ["Olá, Mil Tecidos! Montei este pedido de orçamento pelo site:", ""];
    l.forEach((it, n) => {
      const q = aMetro(it) ? `: ${fmtQtd(it.qtd)} m` : it.qtd > 1 ? ` (${fmtQtd(it.qtd)}x)` : "";
      linhas.push(`${n + 1}) ${it.nome}${q}`);
      const det = it.detalhes || [];
      if (nivel >= 3 && det.length) linhas.push(det.join("; ")); else det.forEach(d => linhas.push("- " + d));
      if (it.valor){ temValor = true; total += it.valor * it.qtd; linhas.push(`- Estimativa: ${brl(it.valor * it.qtd)}`); }
      const cortina = it.tipo === "cortina";
      if (/^https?:/.test(it.link || "") && (nivel === 0 || (nivel === 1 && cortina))) linhas.push(`- ${cortina ? "Simulação" : "Link"}: ${it.link}`);
      if (det.length) linhas.push("");
    });
    if (linhas[linhas.length - 1] !== "") linhas.push("");
    if (temValor) linhas.push(`Estimativa das cortinas (simulador): ${brl(total)}`, "");
    const nome = (extra.nome || "").trim(), bairro = (extra.bairro || "").trim(), obs = (extra.obs || "").trim();
    if (nome) linhas.push(`Nome: ${nome}`);
    if (bairro) linhas.push(`Bairro: ${bairro}`);
    if (obs) linhas.push(`Observações: ${obs}`);
    if (nome || bairro || obs) linhas.push("");
    linhas.push("Podem me passar valores e prazo?");
    return linhas.join("\n");
  },
  /* escolhe a versão mais completa que cabe no link; se nenhuma couber, o pedido vai copiado para colar */
  paraWhatsApp(extra){
    for (let nivel = 0; nivel <= 3; nivel++){
      const texto = this.mensagem(extra, nivel);
      if (encodeURIComponent(texto).length <= LIMITE) return {texto};
    }
    return {texto: `Olá, Mil Tecidos! Montei no site um pedido de orçamento com ${store.get().length} itens. Vou colar a lista aqui:`, colar: this.mensagem(extra, 2)};
  }
};
function sync(){
  const n = store.get().reduce((a, i) => a + (aMetro(i) ? 1 : i.qtd || 1), 0);
  $$("[data-qcount]").forEach(el => { el.textContent = n; el.dataset.n = n; });
  $$(".iconbtn[data-open-lista]").forEach(b => b.setAttribute("aria-label", `Minha lista de orçamento: ${n} ${n === 1 ? "item" : "itens"}`));
  renderLista();
  atualizarEnvio();
}

/* gaveta da lista */
function renderLista(){
  const box = $("#lista-body"); if (!box) return;
  const l = store.get();
  $("#lista-foot").hidden = !l.length;
  if (!l.length){
    box.innerHTML = `<div class="qempty"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><use href="#i-list"/></svg><p><b>Sua lista está vazia.</b></p><p class="small">Adicione produtos do catálogo ou monte sua cortina no simulador.</p><p style="margin-top:16px"><a class="btn btn--sm" href="${MT.root}orcamento.html#simulador">Montar cortina</a></p></div>`;
    return;
  }
  box.innerHTML = l.map((it, i) => `<div class="qitem">
    ${it.img ? `<img src="${esc(MT.img(it.img))}" alt="" loading="lazy">` : `<span class="qitem__ph"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><use href="#i-curtain"/></svg></span>`}
    <div><b>${esc(it.nome)}</b>${it.cat ? `<small>${esc(it.cat)}</small>` : ""}${(it.detalhes || []).slice(3, 5).map(d => `<small>${esc(d)}</small>`).join("")}
      <div class="qitem__qty"><button type="button" data-qq="${i}" data-d="-1" aria-label="Menos">−</button><span>${fmtQtd(it.qtd)}${aMetro(it) ? " m" : ""}</span><button type="button" data-qq="${i}" data-d="1" aria-label="Mais">+</button></div></div>
    <div style="text-align:right">${it.valor ? `<b style="font-family:var(--display)">${brl(it.valor * it.qtd)}</b>` : ""}<button type="button" class="qitem__rm" data-rm="${i}">remover</button></div>
  </div>`).join("");
}
function abrirLista(){ const d = $("#lista"); if (d && !d.open) d.showModal(); }
MT.abrirLista = abrirLista;

document.addEventListener("click", e => {
  const t = e.target;
  const q = t.closest("[data-qq]"); if (q){ MT.quote.qty(+q.dataset.qq, +q.dataset.d); return; }
  const r = t.closest("[data-rm]"); if (r){ MT.quote.rm(+r.dataset.rm); return; }
  if (t.closest("[data-open-lista]")){ e.preventDefault(); abrirLista(); return; }
  if (t.closest("[data-clear]")){ if (confirm("Limpar toda a lista de orçamento?")) MT.quote.clear(); return; }
  const add = t.closest("[data-add-produto]");
  if (add){
    e.preventDefault();
    const d = add.dataset, qi = d.qtyFrom ? $(d.qtyFrom) : null;
    MT.quote.add({tipo:"produto", id:d.id, nome:d.nome, cat:d.cat, img:d.img, qtd: qi ? lerQtd(qi.value, d.cat === "Tecidos") : 1, link: d.url ? new URL(d.url, location.href).href : ""});
    add.classList.add("is-added"); setTimeout(() => add.classList.remove("is-added"), 1400);
    return;
  }
  const dlgClose = t.closest("[data-close]"); if (dlgClose){ dlgClose.closest("dialog").close(); return; }
  const step = t.closest("[data-step-qty]");
  if (step){ const i = $(step.dataset.target); const m = "metro" in i.dataset; i.value = fmtQtd(lerQtd(passo(lerQtd(i.value, m), +step.dataset.stepQty), m)); return; }
});
document.addEventListener("change", e => { if (e.target.id === "qtd") e.target.value = fmtQtd(lerQtd(e.target.value, "metro" in e.target.dataset)); });
// link para um ponto desta mesma página (menu, busca, lista): fecha a gaveta e rola até lá, sem recarregar
document.addEventListener("click", e => {
  const a = e.target.closest("a[href*='#']"); if (!a || a.getAttribute("href")[0] === "#" || a.target === "_blank" || e.ctrlKey || e.metaKey || e.shiftKey) return;
  if (a.pathname !== location.pathname || a.search || a.hash.length < 2) return;
  const alvo = document.getElementById(decodeURIComponent(a.hash.slice(1))); if (!alvo) return;
  e.preventDefault(); a.closest("dialog")?.close();
  if (alvo.hidden) $$("[data-filtros]").forEach(f => f._limpar());
  alvo.scrollIntoView({behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start"});
});
// fechar dialog clicando no fundo
document.addEventListener("click", e => { if (e.target.tagName === "DIALOG" && !e.target.classList.contains("lightbox")) e.target.close(); });

/* envio da lista: um link de verdade para o WhatsApp, sempre com o pedido atual */
const envio = $("#lista-foot"), envioWa = $("#lista-wa");
const dadosEnvio = () => envio ? Object.fromEntries(new FormData(envio)) : {};
function atualizarEnvio(){
  if (!envioWa) return {};
  const p = MT.quote.paraWhatsApp(dadosEnvio());
  envioWa.href = MT.wa(p.texto);
  return p;
}
if (envio){
  envio.addEventListener("submit", e => e.preventDefault());
  envio.addEventListener("input", atualizarEnvio);
  envioWa.addEventListener("click", () => {
    const p = atualizarEnvio();
    if (p.colar) copiar(p.colar).then(ok => MT.toast(ok ? "Lista grande: copiamos o pedido. Cole na conversa do WhatsApp." : "Lista grande: toque em “Copiar pedido” e cole no WhatsApp."));
    else MT.toast("Abrimos o WhatsApp com o seu pedido. Falta só tocar em enviar.");
  });
  $("#lista-email").addEventListener("click", () => {
    const corpo = MT.quote.mensagem(dadosEnvio(), 2).replace(/\n/g, "\r\n");
    location.href = `mailto:${L.email}?subject=${encodeURIComponent("Pedido de orçamento pelo site")}&body=${encodeURIComponent(corpo)}`;
  });
  $("#lista-copiar").addEventListener("click", async () => MT.toast(await copiar(MT.quote.mensagem(dadosEnvio())) ? "Pedido copiado." : "Não foi possível copiar neste navegador."));
}
// outra aba, botão voltar ou página pré-carregada: mostra sempre a lista atual
addEventListener("storage", e => { if (e.key === KEY || e.key === null) sync(); });
addEventListener("pageshow", e => { if (e.persisted) sync(); });
document.addEventListener("prerenderingchange", () => sync());
document.addEventListener("visibilitychange", () => { if (!document.hidden) sync(); });

/* ---------- cabeçalho, menu e estação ---------- */
const header = $(".header");
const onScroll = () => header && header.classList.toggle("is-scrolled", scrollY > 8);
addEventListener("scroll", onScroll, {passive:true}); onScroll();
$$("[data-open-menu]").forEach(b => b.addEventListener("click", () => $("#menu").showModal()));
const mes = new Date().getMonth() + 1;
$$("[data-season]").forEach(el => { if (el.dataset.season.split(",").map(Number).includes(mes)) el.classList.add("is-season"); });

/* ---------- busca (Ctrl+K) ---------- */
const sd = $("#busca"), si = $("#busca-input"), sr = $("#busca-res");
let sel = 0, res = [];
function buscar(qs){
  const q = norm(qs), idx = MT.busca || [];
  if (!q){
    res = idx.filter(i => i.f);
  } else {
    const achar = parts => idx.map(i => {
      const t = norm(i.t), k = norm(i.k + " " + i.c);
      let sc = 0;
      for (const p of parts){
        if (t.startsWith(p)) sc += 6; else if (t.includes(" " + p)) sc += 4; else if (t.includes(p)) sc += 3; else if (k.includes(p)) sc += 1; else return null;
      }
      return [sc, i];
    }).filter(Boolean).sort((a, b) => b[0] - a[0]).slice(0, 24).map(x => x[1]);
    const ps = palavras(q); res = achar(ps); if (!res.length) res = achar(singular(ps));
    const ordem = [...new Set(res.map(i => i.c))];
    res.sort((a, b) => ordem.indexOf(a.c) - ordem.indexOf(b.c));
  }
  sel = 0;
  if (!res.length){ sr.innerHTML = `<div class="search__empty">Nada encontrado para “${esc(qs)}”.<br><a class="red" href="${MT.wa("Olá! Vocês têm " + qs + "?")}" target="_blank" rel="noopener">Perguntar no WhatsApp</a></div>`; return; }
  let g = "", html = q ? "" : `<div class="search__group">Atalhos</div>`;
  res.forEach((i, n) => {
    if (q && i.c !== g){ g = i.c; html += `<div class="search__group">${esc(g)}</div>`; }
    html += `<a href="${MT.root + i.u}" class="${n === 0 ? "is-sel" : ""}" data-n="${n}">${i.i ? `<img src="${esc(MT.img(i.i))}" alt="" loading="lazy">` : `<img alt="" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E">`}<span><b>${esc(i.t)}</b><span>${esc(i.c)}</span></span></a>`;
  });
  sr.innerHTML = html;
}
function abrirBusca(){ if (!sd) return; if (!sd.open) sd.showModal(); si.value = ""; buscar(""); si.focus(); }
$$("[data-open-busca]").forEach(b => b.addEventListener("click", e => { e.preventDefault(); abrirBusca(); }));
document.addEventListener("keydown", e => {
  if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))){ e.preventDefault(); abrirBusca(); }
});
if (si){
  si.addEventListener("input", () => buscar(si.value));
  si.addEventListener("keydown", e => {
    const items = $$("a[data-n]", sr);
    if (e.key === "ArrowDown" || e.key === "ArrowUp"){
      e.preventDefault(); if (!items.length) return; sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      items.forEach((a, n) => a.classList.toggle("is-sel", n === sel)); items[sel]?.scrollIntoView({block:"nearest"});
    } else if (e.key === "Enter" && items[sel]){ e.preventDefault(); items[sel].click(); }
  });
}

/* ---------- filtros de listagem ---------- */
$$("[data-filtros]").forEach(box => {
  const alvo = $(box.dataset.filtros), cards = $$("[data-g]", alvo), titles = $$(".group-title", alvo);
  const inp = $("input", box), vazio = $(".empty", alvo);
  const chips = $$(".chip[data-grupo]", box), existe = g => chips.some(c => c.dataset.grupo === g);
  let grupo = new URLSearchParams(location.search).get("grupo"); if (!existe(grupo)) grupo = "todos";
  function aplicar(){
    let ps = palavras(inp ? inp.value : ""), vis = 0;
    const tem = (c, ps) => ps.every(p => norm(c.dataset.busca).includes(p));
    if (!cards.some(c => tem(c, ps))) ps = singular(ps);
    cards.forEach(c => {
      const ok = (grupo === "todos" || c.dataset.g === grupo) && tem(c, ps);
      c.hidden = !ok; if (ok) vis++;
    });
    titles.forEach(t => { t.hidden = !cards.some(c => !c.hidden && c.dataset.g === t.dataset.g); });
    if (vazio) vazio.hidden = vis > 0;
    chips.forEach(c => c.setAttribute("aria-pressed", c.dataset.grupo === grupo));
  }
  box.addEventListener("click", e => { const c = e.target.closest("[data-grupo]"); if (!c) return; grupo = c.dataset.grupo; aplicar();
    // guarda o filtro no endereço: ao voltar de um produto a lista continua filtrada
    const u = new URL(location.href); grupo === "todos" ? u.searchParams.delete("grupo") : u.searchParams.set("grupo", grupo);
    try { history.replaceState(null, "", u); } catch(e){}
  });
  box._limpar = () => { grupo = "todos"; if (inp) inp.value = ""; aplicar(); };
  addEventListener("pageshow", aplicar); // o navegador pode devolver o texto do filtro ao voltar
  inp && inp.addEventListener("input", aplicar);
  aplicar();
  // no celular os filtros correm de lado: mostra o que está ligado
  const on = chips.find(c => c.dataset.grupo === grupo);
  if (on && grupo !== "todos") on.parentElement.scrollLeft = on.offsetLeft - on.parentElement.offsetLeft - 20;
});

/* ---------- galeria / lightbox ---------- */
$$("[data-galeria]").forEach(gal => {
  const btns = $$("button", gal); if (!btns.length) return;
  let lb = $("#lightbox");
  if (!lb){
    lb = document.createElement("dialog"); lb.id = "lightbox"; lb.className = "lightbox";
    lb.innerHTML = `<figure><img alt=""><figcaption></figcaption></figure>
      <button class="iconbtn lb-close" data-close aria-label="Fechar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
      <button class="iconbtn lb-prev" aria-label="Anterior"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m15 6-6 6 6 6"/></svg></button>
      <button class="iconbtn lb-next" aria-label="Próxima"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m9 6 6 6-6 6"/></svg></button>`;
    document.body.appendChild(lb);
  }
  let i = 0;
  const show = n => { i = (n + btns.length) % btns.length; const b = btns[i]; $("img", lb).src = b.dataset.full; $("img", lb).alt = b.dataset.cap; $("figcaption", lb).textContent = b.dataset.cap; };
  btns.forEach((b, n) => b.addEventListener("click", () => { show(n); lb.showModal(); lb._nav = show; lb._i = () => i; }));
  $(".lb-prev", lb).onclick = () => lb._nav(lb._i() - 1);
  $(".lb-next", lb).onclick = () => lb._nav(lb._i() + 1);
  lb.addEventListener("keydown", e => { if (e.key === "ArrowLeft") lb._nav(lb._i() - 1); if (e.key === "ArrowRight") lb._nav(lb._i() + 1); });
  lb.addEventListener("click", e => { if (e.target === lb) lb.close(); });
});

/* ---------- mapa sob demanda (não pesa a página) ---------- */
$$("[data-mapa]").forEach(b => b.addEventListener("click", () => {
  const f = document.createElement("iframe");
  f.src = b.dataset.mapa; f.title = "Mapa da loja"; f.loading = "lazy"; f.referrerPolicy = "no-referrer-when-downgrade";
  b.replaceWith(f);
}));

/* ---------- formulário de contato → WhatsApp ---------- */
$$("[data-form-wa]").forEach(f => f.addEventListener("submit", e => {
  e.preventDefault();
  $$("input,textarea", f).forEach(i => { i.value = i.value.trim(); });
  if (!f.reportValidity()) return; // só espaços não vale
  const d = Object.fromEntries(new FormData(f));
  const msg = [`Olá, Mil Tecidos! Sou ${d.nome || ""}.`, d.assunto ? `Assunto: ${d.assunto}` : "", d.mensagem || ""].filter(Boolean).join("\n");
  MT.abrirWa(msg);
}));

/* ---------- transição da imagem do card para a página do produto ---------- */
document.addEventListener("click", e => {
  const a = e.target.closest(".card__title a"); if (!a) return;
  const img = a.closest(".card")?.querySelector(".card__img img");
  if (img && document.startViewTransition !== undefined) img.style.viewTransitionName = "produto";
});
addEventListener("pageshow", () => $$(".card__img img").forEach(i => i.style.viewTransitionName = ""));

/* ---------- imagens que não carregarem ---------- */
document.addEventListener("error", e => { const t = e.target; if (t.tagName === "IMG") t.style.opacity = 0; }, true);

/* ---------- contador animado ---------- */
if ("IntersectionObserver" in window){
  const io = new IntersectionObserver(es => es.forEach(en => {
    if (!en.isIntersecting) return; io.unobserve(en.target);
    const el = en.target, alvo = +el.dataset.count, t0 = performance.now(), d = 1200;
    const tick = t => { const p = Math.min(1, (t - t0) / d); el.textContent = Math.round(alvo * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(tick); };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) el.textContent = alvo; else requestAnimationFrame(tick);
  }), {threshold: .6});
  $$("[data-count]").forEach(el => io.observe(el));
}

sync();
})();
