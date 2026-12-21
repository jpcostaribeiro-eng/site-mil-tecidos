/* Mil Tecidos · comportamento do site (sem dependências) */
(function(){
"use strict";
const MT = window.MT = window.MT || {};
const L = MT.loja || {};
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const brl = v => v.toLocaleString("pt-BR", {style:"currency", currency:"BRL"});
const norm = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

MT.wa = msg => `https://wa.me/${L.whatsapp}?text=${encodeURIComponent(msg)}`;

/* ---------- avisos (toast) ---------- */
let tt;
MT.toast = (msg, acao) => {
  let t = $(".toast");
  if (!t){ t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
  t.innerHTML = esc(msg) + (acao ? ` <button type="button">${esc(acao.t)}</button>` : "");
  if (acao) t.querySelector("button").onclick = () => { acao.f(); t.classList.remove("is-on"); };
  t.classList.add("is-on"); clearTimeout(tt); tt = setTimeout(() => t.classList.remove("is-on"), 4200);
};

/* ---------- lista de orçamento (salva no navegador) ---------- */
const KEY = "mt-orcamento-v1";
const store = {
  get(){ try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch(e){ return this._mem || []; } },
  set(v){ this._mem = v; try { localStorage.setItem(KEY, JSON.stringify(v)); } catch(e){} }
};
MT.quote = {
  list: () => store.get(),
  add(item){
    const l = store.get(), ex = item.tipo === "produto" && l.find(i => i.id === item.id);
    if (ex) ex.qtd = (ex.qtd || 1) + (item.qtd || 1); else l.push(Object.assign({qtd: 1}, item));
    store.set(l); sync();
    MT.toast(`${item.nome} entrou no seu orçamento.`, {t: "Ver lista", f: abrirLista});
  },
  qty(i, d){ const l = store.get(); if (!l[i]) return; l[i].qtd = Math.max(1, (l[i].qtd || 1) + d); store.set(l); sync(); },
  rm(i){ const l = store.get(); l.splice(i, 1); store.set(l); sync(); },
  clear(){ store.set([]); sync(); },
  mensagem(extra = {}){
    const l = store.get(); let total = 0, temValor = false;
    const linhas = ["Olá, Mil Tecidos! Montei este pedido de orçamento pelo site:", ""];
    l.forEach((it, n) => {
      linhas.push(`${n + 1}) ${it.nome}${it.qtd > 1 ? ` (${it.qtd}x)` : ""}`);
      (it.detalhes || []).forEach(d => linhas.push("   • " + d));
      if (it.valor){ temValor = true; total += it.valor * it.qtd; linhas.push(`   • Estimativa: ${brl(it.valor * it.qtd)}`); }
      if (it.link) linhas.push(`   • ${it.tipo === "cortina" ? "Simulação" : "Link"}: ${it.link}`);
    });
    if (temValor) linhas.push("", `Estimativa das cortinas (simulador): ${brl(total)}`);
    if (extra.nome || extra.bairro) linhas.push("", `Nome: ${extra.nome || "-"}` + (extra.bairro ? ` · Bairro: ${extra.bairro}` : ""));
    if (extra.obs) linhas.push(`Observações: ${extra.obs}`);
    return linhas.join("\n");
  }
};
function sync(){
  const n = store.get().reduce((a, i) => a + (i.qtd || 1), 0);
  $$("[data-qcount]").forEach(el => { el.textContent = n; el.dataset.n = n; });
  renderLista();
}

/* gaveta da lista */
function renderLista(){
  const box = $("#lista-body"); if (!box) return;
  const l = store.get();
  $("#lista-foot").hidden = !l.length;
  if (!l.length){
    box.innerHTML = `<div class="qempty"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><use href="#i-list"/></svg><p><b>Sua lista está vazia.</b></p><p class="small">Adicione produtos do catálogo ou monte sua cortina no simulador.</p><p style="margin-top:16px"><a class="btn btn--sm" href="${MT.root}orcamento.html#simulador">Simular cortina</a></p></div>`;
    return;
  }
  box.innerHTML = l.map((it, i) => `<div class="qitem">
    ${it.img ? `<img src="${esc(MT.img(it.img))}" alt="" loading="lazy">` : `<span class="qitem__ph"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><use href="#i-curtain"/></svg></span>`}
    <div><b>${esc(it.nome)}</b>${it.cat ? `<small>${esc(it.cat)}</small>` : ""}${(it.detalhes || []).slice(3, 5).map(d => `<small>${esc(d)}</small>`).join("")}
      <div class="qitem__qty"><button type="button" data-qq="${i}" data-d="-1" aria-label="Menos">−</button><span>${it.qtd}</span><button type="button" data-qq="${i}" data-d="1" aria-label="Mais">+</button></div></div>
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
    MT.quote.add({tipo:"produto", id:d.id, nome:d.nome, cat:d.cat, img:d.img, qtd: qi ? Math.max(1, parseInt(qi.value) || 1) : 1, link: d.url ? new URL(d.url, location.href).href : ""});
    add.classList.add("is-added"); setTimeout(() => add.classList.remove("is-added"), 1400);
    return;
  }
  const dlgClose = t.closest("[data-close]"); if (dlgClose){ dlgClose.closest("dialog").close(); return; }
  const step = t.closest("[data-step-qty]");
  if (step){ const i = $(step.dataset.target); i.value = Math.max(1, (parseInt(i.value) || 1) + +step.dataset.stepQty); return; }
});
// fechar dialog clicando no fundo
document.addEventListener("click", e => { if (e.target.tagName === "DIALOG" && !e.target.classList.contains("lightbox")) e.target.close(); });

const envio = $("#lista-form");
if (envio){
  envio.addEventListener("submit", e => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(envio));
    window.open(MT.wa(MT.quote.mensagem(f)), "_blank", "noopener");
  });
  $("#lista-email")?.addEventListener("click", () => {
    const f = Object.fromEntries(new FormData(envio));
    location.href = `mailto:${L.email}?subject=${encodeURIComponent("Pedido de orçamento pelo site")}&body=${encodeURIComponent(MT.quote.mensagem(f))}`;
  });
}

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
  const q = norm(qs).trim(), idx = MT.busca || [];
  if (!q){
    res = idx.filter(i => i.f);
  } else {
    const parts = q.split(/\s+/);
    res = idx.map(i => {
      const t = norm(i.t), k = norm(i.k + " " + i.c);
      let sc = 0;
      for (const p of parts){
        if (t.startsWith(p)) sc += 6; else if (t.includes(" " + p)) sc += 4; else if (t.includes(p)) sc += 3; else if (k.includes(p)) sc += 1; else return null;
      }
      return [sc, i];
    }).filter(Boolean).sort((a, b) => b[0] - a[0]).slice(0, 24).map(x => x[1]);
    const ordem = [...new Set(res.map(i => i.c))];
    res.sort((a, b) => ordem.indexOf(a.c) - ordem.indexOf(b.c));
  }
  sel = 0;
  if (!res.length){ sr.innerHTML = `<div class="search__empty">Nada encontrado para “${esc(qs)}”.<br><a class="red" href="${MT.wa("Olá! Vocês têm " + qs + "?")}" target="_blank" rel="noopener">Perguntar no WhatsApp</a></div>`; return; }
  let g = "", html = q ? "" : `<div class="search__group">Atalhos</div>`;
  res.forEach((i, n) => {
    if (q && i.c !== g){ g = i.c; html += `<div class="search__group">${esc(g)}</div>`; }
    html += `<a href="${MT.root + i.u}" role="option" aria-selected="${n === 0}" data-n="${n}">${i.i ? `<img src="${esc(MT.img(i.i))}" alt="" loading="lazy">` : `<img alt="" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E">`}<span><b>${esc(i.t)}</b><span>${esc(i.c)}</span></span></a>`;
  });
  sr.innerHTML = html;
}
function abrirBusca(){ if (!sd) return; sd.showModal(); si.value = ""; buscar(""); si.focus(); }
$$("[data-open-busca]").forEach(b => b.addEventListener("click", abrirBusca));
document.addEventListener("keydown", e => {
  if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))){ e.preventDefault(); abrirBusca(); }
});
if (si){
  si.addEventListener("input", () => buscar(si.value));
  si.addEventListener("keydown", e => {
    const items = $$("a[data-n]", sr);
    if (e.key === "ArrowDown" || e.key === "ArrowUp"){
      e.preventDefault(); sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      items.forEach((a, n) => a.setAttribute("aria-selected", n === sel)); items[sel]?.scrollIntoView({block:"nearest"});
    } else if (e.key === "Enter" && items[sel]){ location.href = items[sel].href; }
  });
}

/* ---------- filtros de listagem ---------- */
$$("[data-filtros]").forEach(box => {
  const alvo = $(box.dataset.filtros), cards = $$("[data-g]", alvo), titles = $$(".group-title", alvo);
  const inp = $("input", box), vazio = $(".empty", alvo);
  let grupo = new URLSearchParams(location.search).get("grupo") || "todos";
  function aplicar(){
    const q = norm(inp ? inp.value : "");
    let vis = 0;
    cards.forEach(c => {
      const ok = (grupo === "todos" || c.dataset.g === grupo) && (!q || norm(c.dataset.busca).includes(q));
      c.hidden = !ok; if (ok) vis++;
    });
    titles.forEach(t => { t.hidden = !cards.some(c => !c.hidden && c.dataset.g === t.dataset.g); });
    if (vazio) vazio.hidden = vis > 0;
    $$(".chip[data-grupo]", box).forEach(c => c.setAttribute("aria-pressed", c.dataset.grupo === grupo));
  }
  box.addEventListener("click", e => { const c = e.target.closest("[data-grupo]"); if (!c) return; grupo = c.dataset.grupo; aplicar(); });
  inp && inp.addEventListener("input", aplicar);
  aplicar();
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
  const d = Object.fromEntries(new FormData(f));
  const msg = [`Olá, Mil Tecidos! Sou ${d.nome || ""}.`, d.assunto ? `Assunto: ${d.assunto}` : "", d.mensagem || ""].filter(Boolean).join("\n");
  window.open(MT.wa(msg), "_blank", "noopener");
}));

/* ---------- links de WhatsApp com mensagem ---------- */
$$("[data-wa-msg]").forEach(a => { a.href = MT.wa(a.dataset.waMsg); a.target = "_blank"; a.rel = "noopener"; });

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
