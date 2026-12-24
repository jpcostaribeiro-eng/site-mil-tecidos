#!/usr/bin/env python3
"""
Mil Tecidos · gerador do site estático.

Uso:  python build.py        → gera a pasta dist/ pronta para publicar.
Edite os dados em src/dados/*.json e rode de novo. Não precisa instalar nada.
"""
import datetime, hashlib, html, json, re, shutil
from pathlib import Path
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parent
SRC, DIST = ROOT / "src", ROOT / "dist"
load = lambda n: json.loads((SRC / "dados" / n).read_text(encoding="utf-8"))
LOJA, CAT, SIM = load("loja.json"), load("catalogo.json")["categorias"], load("simulador.json")
HOJE = datetime.date.today()
ANOS = HOJE.year - LOJA["anoFundacao"]
BASE = LOJA["imagensBase"]
DOM = LOJA["dominio"].rstrip("/")

def e(s): return html.escape(str(s), quote=True)
def img(p): return p if p.startswith(("http", "data:")) else BASE + p
def wa(msg): return f"https://wa.me/{LOJA['whatsapp']}?" + urlencode({"text": msg}, quote_via=quote)
def sim_url(r, params): return f"{r}orcamento.html?{urlencode(params)}#simulador"

CAT_LABEL = {"modelos": "Cortinas sob medida", "acabamentos": "Cortinas sob medida", "prontas": "Cortinas prontas",
             "tecidos": "Tecidos", "acessorios": "Acessórios"}
CAT_PAGE = {"modelos": "cortinas-sob-medida.html", "acabamentos": "cortinas-sob-medida.html",
            "prontas": "cortinas-prontas.html", "tecidos": "tecidos.html", "acessorios": "acessorios.html"}
CONTAIN = {"acessorios"}
ALL = {}  # id -> (catkey, item)
for ck, c in CAT.items():
    if ck in ("junina",):
        continue
    for it in c["itens"]:
        ALL[it["id"]] = (ck, it)

def hrs_txt():
    return " · ".join(f"{d}: {t}" for d, t in LOJA["horarios"] if t.lower() != "fechado")

# enquanto a loja não confirmar os horários, o site não mostra nenhum (horário errado faz o cliente perder a viagem)
def hrs_tabela():
    if not LOJA["horariosConfirmados"]:
        return f'<p class="small">Horário de atendimento: <a class="red" href="{wa("Olá! Qual é o horário de atendimento da loja?")}" target="_blank" rel="noopener">consulte pelo WhatsApp</a>.</p>'
    return '<table class="hours"><tbody>' + "".join(f"<tr><td>{e(d)}</td><td>{e(t)}</td></tr>" for d, t in LOJA["horarios"]) + "</tbody></table>"

# palavras que o cliente costuma digitar e que não aparecem no nome do produto
SINONIMOS = {
    "percal": "lencol lençóis fronha roupa de cama", "flanela": "lencol cobertor manta pijama", "soft": "manta cobertor cobertinha",
    "fleece": "manta cobertor", "pele-carneirinho": "manta cobertor tapete", "tricoline": "algodao patchwork camisa",
    "plastico-mesa": "toalha de mesa", "plastico-termico": "toalha de mesa", "tecido-impermeavel": "toalha de mesa area externa",
    "passadeira-soft": "tapete corredor", "passadeira-vinilica": "tapete corredor cozinha", "napa-bagum": "couro estofado sofa",
    "veludo-decoracao": "sofa estofado poltrona", "tecido-decoracao": "sofa estofado almofada", "jacquard": "sofa estofado almofada",
}
def palavras_busca(it):
    n = it["nome"].lower()
    p = [SINONIMOS.get(it["id"], "")]
    if "voil" in n: p.append("voal transparente")
    if "blackout" in n: p.append("blecaute black out escurecer")
    if "varão" in n or "varao" in n: p.append("bastao")
    return " ".join(x for x in p if x)

IMG = {
    "tricoline": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.26.47_ce298d29.jpg",
    "oxford": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.39.26_078de34e.jpg",
    "percal": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.27.01_395bcbdf.jpg",
    "chita": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.25.29_5a99e4d0.jpg",
    "cetim": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.25.10_f9ea83b6.jpg",
    "plastico": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.43.31_13e7c651.jpg",
    "voil": "2025/03/Imagem-do-WhatsApp-de-2025-03-23-as-18.17.04_1c1e276f.jpg",
    "jacquard": "2025/03/Imagem-do-WhatsApp-de-2025-03-23-as-18.19.39_c19871f7.jpg",
    "blackout": "2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.23.05_07b6c314.jpg",
}

# ------------------------------------------------------------------ ícones
SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-wa" viewBox="0 0 24 24"><path fill="currentColor" stroke="none" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4h6a1 1 0 0 1 1 1v1H8V5a1 1 0 0 1 1-1z"/><path d="M16 5h2a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2"/><path d="M8 11h8M8 15h5"/></symbol>
<symbol id="i-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h10"/></symbol>
<symbol id="i-x" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></symbol>
<symbol id="i-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
<symbol id="i-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></symbol>
<symbol id="i-mail" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="i-insta" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></symbol>
<symbol id="i-fb" viewBox="0 0 24 24"><path fill="currentColor" d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H8v4h2v7h4v-7h3l1-4h-4V8.5a.5.5 0 0 1 .5-.5z"/></symbol>
<symbol id="i-ruler" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M3 17 17 3l4 4L7 21z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/></symbol>
<symbol id="i-scissors" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M8.1 8.1 20 20M8.1 15.9 20 4"/></symbol>
<symbol id="i-award" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><circle cx="12" cy="9" r="6"/><path d="m8.5 13.8-1.5 7.2 5-3 5 3-1.5-7.2"/></symbol>
<symbol id="i-chat" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/></symbol>
<symbol id="i-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.8 2.8L16.5 9.5"/></symbol>
<symbol id="i-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></symbol>
<symbol id="i-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></symbol>
<symbol id="i-curtain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h20"/><path d="M4 3c0 6 1 12 4 18H4z"/><path d="M20 3c0 6-1 12-4 18h4z"/><path d="M8 3c0 5 .5 9 2 12M16 3c0 5-.5 9-2 12"/></symbol>
<symbol id="i-calc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h2M14 11h2M8 15h2M14 15h2M8 18h2M14 18h2"/></symbol>
</defs></svg>"""

def ic(name, cls=""):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'

# ------------------------------------------------------------------ partes comuns
NAV = [
    ("Tecidos", "tecidos.html", "mega mega--wide", [
        ("Todos os tecidos", f"{len(CAT['tecidos']['itens'])} tipos a metro", "tecidos.html", IMG["oxford"]),
        ("Cortina e decoração", "Voil, linho, jacquard, veludo", "tecidos.html?grupo=Cortina+e+decora%C3%A7%C3%A3o#itens", IMG["voil"]),
        ("Roupas e artesanato", "Tricoline, cetim, malha, tule", "tecidos.html?grupo=Roupas%2C+cama+e+artesanato#itens", IMG["tricoline"]),
        ("Forros e blackout", "Para forrar e escurecer", "tecidos.html?grupo=Forros+e+blackout#itens", IMG["blackout"]),
        ("Mesa, piso e proteção", "Plásticos e passadeiras", "tecidos.html?grupo=Mesa%2C+piso+e+prote%C3%A7%C3%A3o#itens", IMG["plastico"]),
        ("Festa Junina", "Chita, tricoline e mais", "festa-junina.html", IMG["chita"]),
    ]),
    ("Cortinas", "cortinas-sob-medida.html", "mega", [
        ("Monte sua cortina", "Simulador com envio pelo WhatsApp", "orcamento.html#simulador", "icon:calc"),
        ("Cortinas sob medida", "Com os tecidos da loja", "cortinas-sob-medida.html", CAT["projetos"]["itens"][4]["img"]),
        ("Cortinas prontas", "Pronta-entrega", "cortinas-prontas.html", CAT["prontas"]["itens"][1]["img"]),
        ("Modelos de cortina", "Wave, prega macho e americana", "cortinas-sob-medida.html#modelos", CAT["modelos"]["itens"][0]["img"]),
        ("Como medir", "Guia passo a passo", "como-medir.html", "icon:ruler"),
        ("Trilhos e varões", "Suportes e acessórios", "acessorios.html", "2025/03/Trilho-suico-duplo.jpg"),
    ]),
    ("Acessórios", "acessorios.html", "mega", [
        ("Trilho suíço", "Simples, duplo, triplo", "acessorios.html?grupo=Trilho+su%C3%AD%C3%A7o#itens", "2025/03/Trilho-suico-duplo.jpg"),
        ("Varões", "19 mm e 28 mm", "acessorios.html?grupo=Var%C3%B5es#itens", "2025/03/Kit-varao-grosso-28mm-varios-tamanho.jpg"),
        ("Suportes", "Parede e teto", "acessorios.html?grupo=Suportes#itens", "2025/03/Kit-suporte-teto-28mm.-Cores.jpg"),
        ("Aviamentos", "Ilhós, entretela, ímã", "acessorios.html?grupo=Aviamentos#itens", "2025/03/Ilhos28.jpg"),
    ]),
    ("Cama, mesa e banho", "cama-mesa-banho.html", None, []),
    ("Festa Junina", "festa-junina.html", "season", []),
    ("Sobre", "sobre.html", None, []),
    ("Contato", "contato.html", None, []),
]

def header(r, cur):
    items = []
    for nome, href, kind, sub in NAV:
        here = ' aria-current="page"' if cur == href else ""
        if kind == "season":
            items.append(f'<div class="nav__item" data-season="{",".join(map(str, LOJA["festaJuninaMeses"]))}"><a class="nav__link" href="{r}{href}"{here}>{nome}</a></div>')
        elif kind:
            mega = "".join(f'<a href="{r}{h}">' + (f'<i class="mega__ic">{ic(i[5:])}</i>' if i.startswith("icon:") else f'<img src="{img(i)}" alt="" loading="lazy" width="58" height="58">') + f'<span><b>{e(t)}</b><span>{e(d)}</span></span></a>' for t, d, h, i in sub)
            items.append(f'<div class="nav__item"><a class="nav__link" href="{r}{href}"{here}>{nome}{ic("chev")}</a><div class="{kind}">{mega}</div></div>')
        else:
            items.append(f'<div class="nav__item"><a class="nav__link" href="{r}{href}"{here}>{nome}</a></div>')
    return f"""<a class="skip" href="#conteudo">Ir para o conteúdo</a>
<div class="topbar" role="region" aria-label="Contato rápido"><div class="wrap">
  <div class="topbar__l"><a href="{wa('Olá! Vim pelo site da Mil Tecidos.')}" target="_blank" rel="noopener">{ic("wa")} {LOJA['whatsappExibicao']}</a><a href="{LOJA['mapa']}" target="_blank" rel="noopener">{ic("pin")} {LOJA['endereco']} · {LOJA['bairro']}</a></div>
  <div class="topbar__r">{f'<span style="display:inline-flex;gap:8px;align-items:center">{ic("clock")} {e(hrs_txt())}</span>' if LOJA["horariosConfirmados"] else f'<a href="tel:{LOJA["telefoneLink"]}">{ic("phone")} {LOJA["telefone"]}</a>'}<a href="{LOJA['instagram']}" target="_blank" rel="noopener" aria-label="Instagram">{ic("insta")}</a><a href="{LOJA['facebook']}" target="_blank" rel="noopener" aria-label="Facebook">{ic("fb")}</a></div>
</div></div>
<header class="header"><div class="wrap header__in">
  <a class="logo" href="{r}index.html" aria-label="Mil Tecidos, página inicial"><img src="{img(LOJA['logo'])}" alt="Mil Tecidos · A loja que veste a sua casa" width="169" height="54"></a>
  <nav class="nav" aria-label="Principal">{''.join(items)}</nav>
  <div class="header__tools">
    <button class="iconbtn" type="button" data-open-busca aria-label="Buscar (Ctrl+K)">{ic("search")}</button>
    <button class="iconbtn" type="button" data-open-lista aria-label="Minha lista de orçamento: 0 itens">{ic("list")}<span class="count" data-qcount>0</span></button>
    <a class="btn btn--sm btn--wa header__cta" href="{wa('Olá! Vim pelo site da Mil Tecidos.')}" target="_blank" rel="noopener">{ic("wa")} WhatsApp</a>
    <button class="iconbtn menu-btn" type="button" data-open-menu aria-label="Abrir menu">{ic("menu")}</button>
  </div>
</div></header>"""

def dialogs(r):
    msub = lambda sub: "".join(f'<a href="{r}{h}">{e(t)}</a>' for t, d, h, i in sub)
    mnav = ""
    for nome, href, kind, sub in NAV:
        if kind == "season":
            mnav += f'<a href="{r}{href}">{nome}</a>'
        else:
            mnav += f'<a href="{r}{href}">{nome}{ic("arrow") if not sub else ""}</a>' + (f'<div class="sub">{msub(sub)}</div>' if sub else "")
    return f"""
<dialog class="drawer" id="menu" aria-label="Menu">
  <div class="drawer__head"><img src="{img(LOJA['logo'])}" alt="Mil Tecidos" style="height:40px;width:auto"><button class="iconbtn" data-close aria-label="Fechar menu">{ic("x")}</button></div>
  <div class="drawer__body"><nav class="mnav" aria-label="Menu do celular"><a href="{r}index.html">Início</a>{mnav}</nav></div>
  <div class="drawer__foot"><a class="btn btn--ghost" href="{r}orcamento.html#simulador">{ic("calc")} Monte sua cortina</a><a class="btn btn--wa" href="{wa('Olá! Vim pelo site da Mil Tecidos.')}" target="_blank" rel="noopener">{ic("wa")} Falar no WhatsApp</a></div>
</dialog>
<dialog class="search" id="busca" aria-label="Buscar no site">
  <div class="search__bar">{ic("search")}<input id="busca-input" type="search" placeholder="Busque tecidos, cortinas, trilhos…" aria-label="Buscar" autocomplete="off"><kbd>Esc</kbd></div>
  <div class="search__res" id="busca-res" aria-live="polite"></div>
</dialog>
<dialog class="drawer" id="lista" aria-label="Minha lista de orçamento">
  <div class="drawer__head"><div><b style="font-family:var(--display);font-size:1.4rem">Minha lista de orçamento</b><br><small class="muted">Junte cortinas e produtos e envie tudo de uma vez.</small></div><button class="iconbtn" data-close aria-label="Fechar lista">{ic("x")}</button></div>
  <div class="drawer__body" id="lista-body"></div>
  <form class="drawer__foot" id="lista-foot" hidden>
    <div class="sgrid"><label class="field"><span>Seu nome</span><span class="input"><input name="nome" autocomplete="name"></span></label><label class="field"><span>Bairro</span><span class="input"><input name="bairro"></span></label></div>
    <label class="field"><span>Observações</span><textarea class="textarea" name="obs" style="min-height:64px" placeholder="Ex.: prefiro tons claros, preciso para março"></textarea></label>
    <a class="btn btn--wa" id="lista-wa" href="{wa('Olá! Quero fazer um orçamento.')}" target="_blank" rel="noopener">{ic("wa")} Enviar orçamento pelo WhatsApp</a>
    <div class="lista__links"><button type="button" id="lista-email" class="red">Enviar por e-mail</button><button type="button" id="lista-copiar" class="red">Copiar pedido</button><button type="button" class="muted" data-clear>Limpar lista</button></div>
  </form>
</dialog>
<aside aria-label="Atendimento"><a class="fab" href="{wa('Olá! Vim pelo site da Mil Tecidos e gostaria de um atendimento.')}" target="_blank" rel="noopener" aria-label="Falar com a Mil Tecidos no WhatsApp">{ic("wa")}</a></aside>"""

def footer(r):
    gt = lambda g: f"tecidos.html?{urlencode({'grupo': g})}#itens"
    ga = lambda g: f"acessorios.html?{urlencode({'grupo': g})}#itens"
    hrs = "".join(f"<li>{e(d)}: <b>{e(t)}</b></li>" for d, t in LOJA["horarios"]) if LOJA["horariosConfirmados"] else ""
    return f"""<footer class="footer"><div class="wrap">
  <div class="footer__grid">
    <div class="footer__brand">
      <a class="footer__logo" href="{r}index.html"><img src="{img(LOJA['logo'])}" alt="Mil Tecidos" width="138" height="44" loading="lazy"></a>
      <p>{e(LOJA['slogan'])}. Tecidos, cortinas sob medida e acessórios em {LOJA['cidade']} há {ANOS} anos.</p>
      <div class="footer__social"><a href="{LOJA['instagram']}" target="_blank" rel="noopener" aria-label="Instagram">{ic("insta")}</a><a href="{LOJA['facebook']}" target="_blank" rel="noopener" aria-label="Facebook">{ic("fb")}</a><a href="{wa('Olá!')}" target="_blank" rel="noopener" aria-label="WhatsApp">{ic("wa")}</a></div>
    </div>
    <div><h2>Cortinas</h2><ul><li><a href="{r}cortinas-sob-medida.html">Sob medida</a></li><li><a href="{r}cortinas-prontas.html">Prontas</a></li><li><a href="{r}produto/wave.html">Modelo Wave</a></li><li><a href="{r}produto/prega-macho.html">Prega Macho</a></li><li><a href="{r}produto/prega-americana.html">Prega Americana</a></li><li><a href="{r}orcamento.html#simulador">Monte sua cortina</a></li></ul></div>
    <div><h2>Tecidos</h2><ul><li><a href="{r}{gt('Cortina e decoração')}">Cortina e decoração</a></li><li><a href="{r}{gt('Forros e blackout')}">Forros e blackout</a></li><li><a href="{r}{gt('Roupas, cama e artesanato')}">Roupas e artesanato</a></li><li><a href="{r}{gt('Mesa, piso e proteção')}">Plásticos de mesa</a></li><li><a href="{r}cama-mesa-banho.html">Cama, mesa e banho</a></li><li><a href="{r}festa-junina.html">Festa Junina</a></li></ul></div>
    <div><h2>Acessórios</h2><ul><li><a href="{r}{ga('Trilho suíço')}">Trilho suíço</a></li><li><a href="{r}{ga('Varões')}">Varões</a></li><li><a href="{r}{ga('Suportes')}">Suportes</a></li><li><a href="{r}{ga('Aviamentos')}">Aviamentos</a></li><li><a href="{r}como-medir.html">Como medir</a></li></ul></div>
    <div><h2>A loja</h2><ul>
      <li><a href="{LOJA['mapa']}" target="_blank" rel="noopener">{e(LOJA['endereco'])}<br>{e(LOJA['bairro'])} · {e(LOJA['cidade'])}-{LOJA['uf']}</a></li>
      <li><a class="nowrap" href="tel:{LOJA['telefoneLink']}">{LOJA['telefone']}</a><br><a class="nowrap" href="{wa('Olá!')}" target="_blank" rel="noopener">{LOJA['whatsappExibicao']} (WhatsApp)</a></li>
      <li><a href="mailto:{LOJA['email']}">{LOJA['email']}</a></li>
      {hrs}
    </ul></div>
  </div>
  <div class="footer__bottom"><span>© {HOJE.year} {LOJA['nome']} · {LOJA['cidade']}-{LOJA['uf']}</span><span><a href="{r}sobre.html">Sobre</a> · <a href="{r}contato.html">Contato</a> · <a href="{r}politica-de-privacidade.html">Política de privacidade</a></span></div>
</div></footer>"""

def resumir(s, n=158):
    """Descrição para o Google: corta em palavra inteira se passar do tamanho mostrado."""
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"

ASSET_V = {}
def asset(r, name):
    return f"{r}assets/{name}?v={ASSET_V.get(name, '1')}"

def page(path, title, desc, body, cur="", scripts=("app",), jsonld=None, og_img=None, body_class="", noindex=False):
    depth = path.count("/")
    r = "../" * depth
    desc = resumir(desc)
    # links de WhatsApp prontos no HTML: funcionam mesmo se o JavaScript não carregar
    body = re.sub(r'data-wa-msg="([^"]*)"', lambda m: f'{m.group(0)} href="{e(wa(html.unescape(m.group(1))))}" target="_blank" rel="noopener"', body)
    full_title = title if "Mil Tecidos" in title else f"{title} | Mil Tecidos"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    og = img(og_img or CAT["projetos"]["itens"][4]["img"])
    js = "".join(f'<script src="{asset(r, f"js/{s}.js")}" defer></script>' for s in scripts)
    doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">{BASE_404 if path == "404.html" else ""}
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex">' if noindex else ''}
<link rel="canonical" href="{DOM}/{path if path != 'index.html' else ''}">
<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Mil Tecidos">
<meta property="og:title" content="{e(full_title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{e(og)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#dc1f27">
<link rel="icon" href="{r}favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{r}site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="{BASE.split('/wp-content')[0]}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400..700&family=Rajdhani:wght@600;700&display=swap">
<link rel="stylesheet" href="{asset(r, 'css/site.css')}">
<script>window.MT={{root:"{r}"}}</script>
<script src="{asset(r, 'js/dados.js')}" defer></script>{js}
<script type="speculationrules">{{"prerender":[{{"where":{{"and":[{{"href_matches":"/*"}},{{"not":{{"selector_matches":"[target=_blank]"}}}}]}},"eagerness":"moderate"}}]}}</script>
{ld}
</head>
<body class="{body_class}">
{SPRITE}
{header(r, cur)}
<main id="conteudo">
{body}
</main>
{footer(r)}
{dialogs(r)}
</body>
</html>"""
    out = DIST / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    PAGES.append(path)

PAGES = []
# a página 404 abre em qualquer endereço, então precisa saber onde fica a raiz do site
BASE_404 = """<script>document.write('<base href="'+(/github\\.io$/.test(location.hostname)?'/'+location.pathname.split('/')[1]+'/':'/')+'">')</script>"""

# ------------------------------------------------------------------ componentes
def crumbs(r, trail):
    lis = "".join(f'<li><a href="{r}{h}">{e(t)}</a></li>' if h else f'<li aria-current="page">{e(t)}</li>' for t, h in trail)
    return f'<nav aria-label="Você está em"><ol class="crumbs">{lis}</ol></nav>'

def crumbs_ld(trail):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, **({"item": f"{DOM}/{h}"} if h else {})} for i, (t, h) in enumerate(trail)]}

def card(it, ck, r, show_group=True):
    url = f"{r}produto/{it['id']}.html"
    g = it.get("grupo", CAT[ck]["nome"])
    contain = " card--contain" if ck in CONTAIN else ""
    sim = it.get("simular")
    simlink = f'<a class="card__sim" href="{sim_url(r, sim)}">Ver em cortina</a>' if sim else ""
    busca = f"{it['nome']} {it.get('desc','')} {g} {palavras_busca(it)}".strip()
    return f"""<article class="card{contain}" data-g="{e(g)}" data-busca="{e(busca)}">
  <div class="card__img"><img src="{img(it['img'])}" alt="{e(it['nome'])}" loading="lazy" decoding="async" width="400" height="500"></div>
  <div class="card__body">
    {f'<span class="card__kicker">{e(g)}</span>' if show_group else ''}
    <h3 class="card__title"><a href="{url}">{e(it['nome'])}</a></h3>
    <p class="card__desc">{e(it.get('desc',''))}</p>
    <div class="card__foot">{simlink}<button type="button" class="card__add" data-add-produto data-id="{it['id']}" data-nome="{e(it['nome'])}" data-cat="{e(CAT_LABEL.get(ck, ''))}" data-img="{it['img']}" data-url="{url}">{ic("plus")}<span>Orçamento</span></button></div>
  </div>
</article>"""

def filtros(target, grupos, placeholder):
    chips = '<button type="button" class="chip" data-grupo="todos" aria-pressed="true">Todos</button>' + "".join(
        f'<button type="button" class="chip" data-grupo="{e(g)}" aria-pressed="false">{e(g)} <small>{n}</small></button>' for g, n in grupos)
    return f"""<div class="filters" data-filtros="{target}">
  <div class="filters__search">{ic("search")}<input type="search" placeholder="{e(placeholder)}" aria-label="Filtrar"></div>
  <div class="filters__chips" role="group" aria-label="Filtrar por grupo">{chips}</div>
</div>"""

def grupos_de(itens):
    out = {}
    for it in itens:
        out[it.get("grupo", "Outros")] = out.get(it.get("grupo", "Outros"), 0) + 1
    return list(out.items())

def listing(ck, r, itens=None, titled=True):
    itens = itens or CAT[ck]["itens"]
    ordem = list(dict.fromkeys(it.get("grupo") for it in itens))
    itens = sorted(itens, key=lambda it: ordem.index(it.get("grupo")))
    html_ = ""
    last = None
    for it in itens:
        g = it.get("grupo")
        if titled and g and g != last:
            n = sum(1 for x in itens if x.get("grupo") == g)
            html_ += f'<h2 class="group-title" data-g="{e(g)}">{e(g)} <small>{n} {"item" if n == 1 else "itens"}</small></h2>'
            last = g
        html_ += card(it, ck, r, show_group=not titled)
    return html_ + '<p class="empty" hidden>Nada encontrado com esse filtro. <a class="red" href="#" data-open-busca>Buscar em todo o site</a></p>'

def cta_band(r, titulo="Não achou o que procura?", texto="Pergunte pelo WhatsApp: mandamos fotos dos tecidos, cores e estampas que estão na loja agora.", cortina=False):
    if cortina:
        btns = f'''<a class="btn btn--light" href="{r}orcamento.html#simulador">{ic("calc")} Montar minha cortina</a><a class="btn btn--dark" href="{wa('Olá! Quero um orçamento de cortina.')}" target="_blank" rel="noopener">{ic("wa")} Falar no WhatsApp</a>'''
    else:
        btns = f'''<a class="btn btn--light" href="{wa('Olá! Estou procurando um tecido. Vocês têm...')}" target="_blank" rel="noopener">{ic("wa")} Perguntar no WhatsApp</a><a class="btn btn--dark" href="{r}tecidos.html">Ver todos os tecidos {ic("arrow")}</a>'''
    return f"""<section class="section section--tight"><div class="wrap"><div class="ctaband reveal">
  <div><h2>{titulo}</h2><p>{texto}</p></div>
  <div class="ctaband__btns">{btns}</div>
</div></div></section>"""

def visita(r):
    return f"""<div class="visit reveal">
  <div class="visit__map"><button type="button" data-mapa="{LOJA['mapaEmbed']}">{ic("pin")}<span>Ver mapa da loja</span><small class="muted" style="font-family:var(--body);font-weight:400;font-size:.85rem">O mapa só carrega quando você clicar</small></button></div>
  <div class="visit__info">
    <div><span class="eyebrow">Visite a loja</span><h2 class="h-m" style="margin-top:10px">Venha ver e tocar os tecidos</h2></div>
    <ul class="contact-list">
      <li><a href="{LOJA['mapa']}" target="_blank" rel="noopener">{ic("pin")}<span><small>Endereço</small>{e(LOJA['endereco'])} · {e(LOJA['bairro'])}, {e(LOJA['cidade'])}-{LOJA['uf']}</span></a></li>
      <li><a href="{wa('Olá! Vim pelo site da Mil Tecidos.')}" target="_blank" rel="noopener">{ic("wa")}<span><small>WhatsApp</small>{LOJA['whatsappExibicao']}</span></a></li>
      <li><a href="tel:{LOJA['telefoneLink']}">{ic("phone")}<span><small>Telefone</small>{LOJA['telefone']}</span></a></li>
      <li><a href="mailto:{LOJA['email']}">{ic("mail")}<span><small>E-mail</small>{LOJA['email']}</span></a></li>
    </ul>
    <div>{hrs_tabela()}</div>
    <a class="btn btn--ghost" href="{LOJA['mapa']}" target="_blank" rel="noopener">{ic("pin")} Como chegar</a>
  </div>
</div>"""

LOCAL_LD = {
    "@context": "https://schema.org", "@type": "HomeGoodsStore", "name": LOJA["nome"], "slogan": LOJA["slogan"],
    "url": DOM + "/", "image": img(LOJA["logo"]), "email": LOJA["email"], "telephone": [LOJA["telefone"], LOJA["whatsappExibicao"]],
    "foundingDate": str(LOJA["anoFundacao"]),
    "address": {"@type": "PostalAddress", "streetAddress": LOJA["endereco"] + " - " + LOJA["bairro"], "addressLocality": LOJA["cidade"], "addressRegion": LOJA["uf"], "addressCountry": "BR"},
    "sameAs": [LOJA["instagram"], LOJA["facebook"]],
}

def simulador_html(r, data_url="0"):
    return f"""<div data-simulador data-url="{data_url}"><noscript><p style="padding:24px">O simulador precisa de JavaScript. <a class="red" href="{wa('Olá! Quero um orçamento de cortina.')}">Peça seu orçamento pelo WhatsApp</a>.</p></noscript></div>"""

# ------------------------------------------------------------------ páginas
def home():
    r = ""
    P = CAT["projetos"]["itens"]
    nt = len(CAT["tecidos"]["itens"])
    tec_ids = ["linho-sintetico", "voil-suico", "jacquard", "tricoline", "cetim", "soft",
               "blackout-70", "forro-oxford", "forro-microfibra", "plastico-mesa", "plastico-termico", "passadeira-soft"]
    tecs = [ALL[i][1] for i in tec_ids]
    gr = {}
    for t in tecs: gr[t["grupo"]] = gr.get(t["grupo"], 0) + 1
    tec_cards = "".join(card(t, "tecidos", r) for t in tecs)
    tec_opts = "".join(f'<option value="{k}"{" selected" if k == SIM["padrao"]["tecido"] else ""}>{e(v["nome"])}</option>' for k, v in SIM["tecidos"].items())
    cats = [
        ("cat--big", f"Tecidos a metro", f"{nt} tipos para decoração, roupas, artesanato e mesa", "tecidos.html", IMG["oxford"]),
        ("", "Cortinas sob medida", "Wave, prega macho e americana", "cortinas-sob-medida.html", P[0]["img"]),
        ("", "Cortinas prontas", "Pronta-entrega", "cortinas-prontas.html", CAT["prontas"]["itens"][1]["img"]),
        ("", "Cama, mesa e banho", "Percal, flanela, plásticos de mesa", "cama-mesa-banho.html", IMG["percal"]),
        ("", "Trilhos e acessórios", f"{len(CAT['acessorios']['itens'])} itens para a sua cortina", "acessorios.html", CAT["modelos"]["itens"][0]["img"]),
    ]
    cat_html = "".join(f'''<a class="cat {c}" href="{h}"><img src="{img(i)}" alt="" loading="lazy" decoding="async" width="800" height="800"><div class="cat__txt"><h3>{e(t)}</h3><small>{e(d)}</small></div><span class="cat__go">{ic("arrow")}</span></a>''' for c, t, d, h, i in cats)
    mini = "".join(f'''<a href="produto/{m['id']}.html" class="mini"><img src="{img(m['img'])}" alt="" loading="lazy" width="120" height="120"><span>{e(m['nome'].replace('Modelo ', ''))}</span></a>''' for m in CAT["modelos"]["itens"])
    body = f"""
<section class="hero"><div class="wrap hero__grid">
  <div class="reveal">
    <span class="eyebrow">Loja de tecidos em {LOJA['cidade']} desde {LOJA['anoFundacao']}</span>
    <h1 class="h-xl">A loja que <em>veste</em> a sua casa.</h1>
    <p class="lead">Tecidos a metro para decoração, roupas, artesanato e mesa. Cortinas sob medida e prontas, trilhos, varões, cama, mesa e banho. Tudo num lugar só, com atendimento de loja de família.</p>
    <div class="hero__ctas"><a class="btn" href="tecidos.html">Ver os tecidos {ic("arrow")}</a><a class="btn btn--ghost" href="orcamento.html#simulador">{ic("calc")} Montar minha cortina</a></div>
    <div class="hero__facts"><div><b><span data-count="{ANOS}">{ANOS}</span></b><span>anos de loja</span></div><div><b>{nt}+</b><span>tipos de tecido a metro</span></div><div><b>{len(CAT['acessorios']['itens']) + len(CAT['prontas']['itens'])}+</b><span>acessórios e cortinas prontas</span></div></div>
  </div>
  <div class="mosaic">
    <figure><img src="{img(IMG['tricoline'])}" alt="Rolos de tricoline coloridos e estampados" width="1600" height="1200" fetchpriority="high"><figcaption>Tricoline</figcaption></figure>
    <figure><img src="{img(IMG['oxford'])}" alt="Tecido oxford em várias cores" width="1600" height="1200" loading="lazy"><figcaption>Oxford</figcaption></figure>
    <figure><img src="{img(P[4]['img'])}" alt="Cortina de voil sob medida feita pela Mil Tecidos" width="1280" height="960" loading="lazy"><figcaption>Cortina sob medida</figcaption></figure>
  </div>
</div></section>

<section class="trust"><div class="wrap"><ul>
  <li>{ic("award")}<span><b>Desde {LOJA['anoFundacao']}</b><span>Empresa de família, de pai para filhas</span></span></li>
  <li>{ic("scissors")}<span><b>{nt}+ tecidos a metro</b><span>Decoração, roupas, artesanato e mesa</span></span></li>
  <li>{ic("curtain")}<span><b>Cortinas sob medida</b><span>Confecção própria</span></span></li>
  <li>{ic("chat")}<span><b>Atendimento no WhatsApp</b><span>Com fotos dos tecidos e cores</span></span></li>
</ul></div></section>

<section class="section"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Navegue pela loja</span><h2 class="h-l">O que você procura hoje?</h2></div><p>Tecido para costurar, para decorar ou para forrar a mesa, cortina pronta ou sob medida: escolha uma seção.</p></div>
  <div class="cats reveal-stagger">{cat_html}</div>
</div></section>

<section class="section section--linen"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Tecidos a metro</span><h2 class="h-l">Para cada uso, um tecido</h2></div><a class="link" href="tecidos.html">Ver os {nt} tecidos {ic("arrow")}</a></div>
  {filtros('#home-tecidos', list(gr.items()), 'Filtrar tecidos')}
  <div class="grid grid--4 rail" id="home-tecidos">{tec_cards}<p class="empty" hidden>Nada encontrado.</p></div>
</div></section>

<section class="section section--tight" data-season="{",".join(map(str, LOJA["festaJuninaMeses"]))}"><div class="wrap"><a class="season reveal" href="festa-junina.html">
  <img src="{img(IMG['chita'])}" alt="" loading="lazy" width="1600" height="1200">
  <span><span class="eyebrow eyebrow--plain" style="color:#fff">Coleção da temporada</span><b>Festa Junina</b><small>Chita, tricoline, roupas, chapéus e enfeites para o arraiá.</small></span>
  <span class="btn btn--light">Ver a coleção {ic("arrow")}</span>
</a></div></section>

<section class="section"><div class="wrap split split--curtain">
  <div class="reveal">
    <span class="eyebrow">Cortinas</span>
    <h2 class="h-l" style="margin:12px 0 16px">Precisa de cortina? A gente faz sob medida.</h2>
    <p class="lead">Escolha o tecido aqui na loja, o modelo e o acabamento. A gente confecciona a cortina no tamanho da sua janela. Também temos cortinas prontas.</p>
    <div class="minis">{mini}</div>
    <div class="hero__ctas"><a class="btn" href="orcamento.html#simulador">{ic("calc")} Montar minha cortina</a><a class="btn btn--ghost" href="cortinas-prontas.html">Cortinas prontas</a></div>
  </div>
  <div class="hero__media">
    <div class="hero__img"><img src="{img(P[0]['img'])}" alt="Cortina sob medida em quarto, feita pela Mil Tecidos" width="1280" height="960" loading="lazy"></div>
    <div class="qs" data-qs>
      <h3><i>{ic("calc")}</i>Monte sua cortina</h3>
      <p>Coloque a medida da parede e escolha o tecido.</p>
      <div class="qs__row">
        <label class="field"><span>Largura</span><span class="input input--unit" data-unit="m"><input name="qW" inputmode="decimal" value="{SIM['padrao']['W']}"></span></label>
        <label class="field"><span>Altura</span><span class="input input--unit" data-unit="m"><input name="qH" inputmode="decimal" value="{SIM['padrao']['H']}"></span></label>
      </div>
      <label class="field"><span>Tecido</span><span class="input"><select name="qT">{tec_opts}</select></span></label>
      <div class="qs__out"><span>Tecido para uma wave<br>na parede toda</span><b data-qs-out>–</b></div>
      <a class="btn btn--block" data-qs-go href="orcamento.html#simulador">Continuar montando {ic("arrow")}</a>
    </div>
  </div>
</div></section>

<section class="section section--linen"><div class="wrap split">
  <div class="split__img reveal"><img src="{img(IMG['percal'])}" alt="Rolos de percal estampado" loading="lazy" width="1600" height="1200"></div>
  <div class="reveal"><span class="eyebrow">Cama, mesa e banho</span><h2 class="h-l" style="margin:12px 0 16px">Para a cama, a mesa e a casa toda</h2>
  <p class="lead">Percal e flanela para lençóis, soft e pele de carneirinho para mantas, plásticos e tecidos impermeáveis para a mesa, passadeiras para o corredor. E produtos prontos de cama, mesa e banho na loja.</p>
  <div class="hero__ctas"><a class="btn" href="cama-mesa-banho.html">Ver cama, mesa e banho {ic("arrow")}</a></div></div>
</div></section>

<section class="section"><div class="wrap split">
  <div class="reveal">
    <span class="eyebrow">Nossa história</span>
    <h2 class="h-l" style="margin:12px 0 18px">De pai para filhas, desde {LOJA['anoFundacao']}</h2>
    <div class="prose lead"><p>A Mil Tecidos nasceu do sonho do Sr. Valdemar e hoje é tocada pelas filhas, com o mesmo cuidado no atendimento e na qualidade.</p><p>Temos uma grande variedade de tecidos para você e para a sua casa, confeccionamos cortinas sob medida e trabalhamos com cortinas prontas, varões, trilho suíço, cama, mesa e banho e plásticos para mesa.</p></div>
    <ul class="checks"><li>{ic("check")}Equipe que entende de tecido e ajuda a escolher</li><li>{ic("check")}Fotos dos tecidos e cores pelo WhatsApp</li><li>{ic("check")}Tecido, confecção e acessórios num lugar só</li></ul>
    <p style="margin-top:26px"><a class="link" href="sobre.html">Conheça a loja {ic("arrow")}</a></p>
  </div>
  <div class="split__img reveal"><img src="{img(IMG['jacquard'])}" alt="Rolos de jacquard na loja" loading="lazy" width="1200" height="1600"><div class="split__badge"><b>{ANOS}</b><span>anos</span></div></div>
</div></section>

<section class="section section--linen"><div class="wrap">{visita(r)}</div></section>
{cta_band(r)}
"""
    page("index.html", f"Mil Tecidos · Tecidos, cortinas e cama, mesa e banho em {LOJA['cidade']}",
         f"Loja de tecidos em {LOJA['cidade']} há {ANOS} anos: {nt} tipos de tecido a metro, cortinas sob medida e prontas, trilhos, varões, cama, mesa e banho. Atendimento pelo WhatsApp.",
         body, scripts=("app", "simulador"), jsonld=[LOCAL_LD], og_img=IMG["tricoline"])

def cama_mesa_banho():
    r = ""
    trail = [("Início", "index.html"), ("Cama, mesa e banho", None)]
    secoes = [("Para a cama", "Lençóis, fronhas, mantas e cobertores", ["percal", "flanela", "soft", "pele-carneirinho", "fleece"]),
              ("Para a mesa", "Toalhas e proteção para a mesa", ["plastico-mesa", "plastico-termico", "tecido-impermeavel", "oxford", "jacquard"]),
              ("Para a casa", "Corredores, cozinha, lavanderia e estofados", ["passadeira-soft", "passadeira-vinilica", "antiderrapante", "napa-bagum"])]
    blocos = "".join(f'''<h2 class="group-title">{e(t)} <small>{e(d)}</small></h2>''' + "".join(card(ALL[i][1], "tecidos", r) for i in ids) for t, d, ids in secoes)
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Cama, mesa e banho</h1>
  <p class="lead">Tecidos a metro para lençóis, mantas, toalhas de mesa e passadeiras, e produtos prontos de cama, mesa e banho na loja. O estoque de prontos muda com frequência: pergunte e mandamos fotos.</p>
  <div class="phero__ctas"><a class="btn btn--wa" data-wa-msg="Olá! Quero saber o que vocês têm de cama, mesa e banho.">{ic("wa")} Ver o que tem na loja</a></div>
</div></section>
<section class="section section--tight"><div class="wrap"><div class="grid">{blocos}</div></div></section>
{cta_band(r)}"""
    page("cama-mesa-banho.html", "Cama, mesa e banho", f"Percal, flanela, soft, plásticos de mesa, passadeiras e produtos de cama, mesa e banho na Mil Tecidos, em {LOJA['cidade']}.",
         body, cur="cama-mesa-banho.html", jsonld=[crumbs_ld(trail)], og_img=IMG["percal"])

def sob_medida():
    r = ""
    P = CAT["projetos"]["itens"]
    tecs = [it for it in CAT["tecidos"]["itens"] if it.get("simular", {}).get("tecido")]
    modelos = "".join(f"""<a class="mcard reveal" href="produto/{m['id']}.html"><img src="{img(m['img'])}" alt="{e(m['nome'])}" loading="lazy" width="600" height="800"><small>Modelo</small><h3>{e(m['nome'].replace('Modelo ',''))}</h3><p>{e(m['indicado'])}</p><span class="link">Ver detalhes {ic("arrow")}</span></a>""" for m in CAT["modelos"]["itens"])
    galeria = "".join(f'<button type="button" data-full="{img(p["img"])}" data-cap="{e(p["nome"])}"><img src="{img(p["img"])}" alt="" loading="lazy" width="1280" height="960"><span>{e(p["nome"])}</span></button>' for p in P)
    faq = [
        ("Posso trazer meu próprio tecido para confeccionar?", "Confeccionamos as cortinas com os tecidos e acessórios comprados na nossa loja. Assim garantimos o resultado e o acabamento."),
        ("Quanto tecido vai numa cortina?", "Depende do modelo: o wave usa cerca de 2,2 vezes a largura da cortina, a prega macho 2,5 vezes e a prega americana 3 vezes. O simulador faz essa conta para você."),
        ("Vocês medem e instalam?", "Não. Somos uma loja de tecidos: você tira as medidas, com a ajuda do nosso guia Como medir, e nós confeccionamos a cortina. A instalação fica por sua conta ou de um instalador da sua confiança. Trilhos, varões e suportes você encontra aqui na loja."),
        ("Quanto custa uma cortina sob medida?", "Depende do tecido, do modelo, do tamanho e dos acessórios, e tudo é conversado no atendimento. Monte a sua no simulador e envie pelo WhatsApp: a loja responde com valores e prazo."),
        ("Trilho suíço ou varão?", "O trilho suíço é discreto e obrigatório no modelo wave. O varão aparece mais e combina com cortinas de ilhós e argolas. Para voil + blackout, use trilho ou varão duplo."),
        ("Qual tecido escurece o quarto?", "O blackout. Você pode usar uma cortina de blackout separada atrás do voil (em trilho duplo) ou forrar a cortina com blackout."),
    ]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    trail = [("Início", "index.html"), ("Cortinas sob medida", None)]
    body = f"""
<section class="phero phero--img"><img src="{img(P[0]['img'])}" alt="" fetchpriority="high" width="1280" height="960"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Cortinas sob medida</h1>
  <p class="lead">Escolha o tecido, o modelo e o acabamento. Nós confeccionamos a cortina no tamanho da sua janela, pronta para pendurar.</p>
  <div class="phero__ctas"><a class="btn" href="orcamento.html#simulador">{ic("calc")} Montar minha cortina</a><a class="btn btn--light" href="como-medir.html">{ic("ruler")} Como medir</a></div>
</div></section>
<section class="section" id="modelos"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Modelos</span><h2 class="h-l">Escolha o caimento</h2></div><p>O modelo define o visual, a quantidade de tecido e o tipo de trilho.</p></div>
  <div class="models">{modelos}</div>
</div></section>
<section class="section section--linen"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Acabamentos</span><h2 class="h-l">Detalhes na barra</h2></div><p>Um acabamento diferente na barra muda o resultado final.</p></div>
  <div class="grid grid--3 reveal-stagger">{''.join(card(a, 'acabamentos', r, show_group=False) for a in CAT['acabamentos']['itens'])}</div>
</div></section>
<section class="section"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Tecidos</span><h2 class="h-l">Tecidos para a sua cortina</h2></div><a class="link" href="tecidos.html#guia">Guia de luz e privacidade {ic("arrow")}</a></div>
  <div class="grid grid--5 rail reveal-stagger">{''.join(card(t, 'tecidos', r) for t in tecs)}</div>
</div></section>
<section class="section section--dark"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Projetos</span><h2 class="h-l">Cortinas que já fizemos</h2></div></div>
  <div class="gallery" data-galeria>{galeria}</div>
</div></section>
<section class="section section--linen"><div class="wrap">
  <div class="shead shead--center"><span class="eyebrow eyebrow--plain">Como funciona</span><h2 class="h-l">Da escolha do tecido à cortina pronta</h2></div>
  <div class="steps reveal-stagger">
    <div class="step"><h3>Escolha</h3><p>Tecido, cor e modelo, no site ou na loja. Considere textura, transparência e quanto de luz você quer.</p></div>
    <div class="step"><h3>Medida</h3><p>Você mede a parede e a janela com a ajuda do nosso guia. Na dúvida, mande uma foto pelo WhatsApp.</p></div>
    <div class="step"><h3>Confecção</h3><p>Corte, costura, pregas e barra feitos sob medida, para um caimento perfeito.</p></div>
    <div class="step"><h3>Pronta para pendurar</h3><p>A cortina fica pronta para você colocar no trilho ou no varão. Suportes e acessórios também estão aqui na loja.</p></div>
  </div>
</div></section>
<section class="section"><div class="wrap wrap--narrow">
  <div class="shead shead--center"><span class="eyebrow eyebrow--plain">Dúvidas frequentes</span><h2 class="h-l">Perguntas sobre cortina sob medida</h2></div>
  <div class="faq">{faq_html}</div>
</div></section>
{cta_band(r, "Pronto para começar?", "Monte sua cortina no simulador e envie para a loja pelo WhatsApp. Quem atender confere as medidas e passa valores e prazo.", cortina=True)}"""
    page("cortinas-sob-medida.html", f"Cortinas sob medida em {LOJA['cidade']}",
         "Cortinas sob medida nos modelos wave, prega macho e prega americana, com tecidos da loja, forro, barra e trilho. Simule e peça seu orçamento.",
         body, cur="cortinas-sob-medida.html", jsonld=[crumbs_ld(trail), faq_ld], og_img=P[0]["img"])

def listagem(path, ck, titulo, lead, placeholder, intro_extra="", depois="", cur=None, og=None, cortina=False):
    r = ""
    trail = [("Início", "index.html"), (titulo, None)]
    itens = CAT[ck]["itens"]
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>{e(titulo)}</h1>
  <p class="lead">{lead}</p>
</div></section>
{intro_extra}
<section class="section section--tight" id="itens"><div class="wrap">
  {filtros('#lista-' + ck, grupos_de(itens), placeholder)}
  <div class="grid" id="lista-{ck}">{listing(ck, r)}</div>
</div></section>
{depois}
{cta_band(r, "Precisa de ajuda para escolher?", "Monte sua cortina no simulador ou fale com a loja pelo WhatsApp.", cortina=True) if cortina else cta_band(r)}"""
    page(path, titulo, f"{titulo} da Mil Tecidos em {LOJA['cidade']}. " + lead.split(".")[0] + ".", body, cur=cur or path, jsonld=[crumbs_ld(trail)], og_img=og or itens[0]["img"])

def prontas():
    listagem("cortinas-prontas.html", "prontas", "Cortinas prontas",
             "Modelos a pronta-entrega para quarto, sala e cozinha. Tamanhos e cores mudam conforme o estoque: adicione ao orçamento e a loja confirma a disponibilidade.",
             "Filtrar cortinas prontas", cur="cortinas-sob-medida.html", cortina=True)

def tecidos():
    guia = f"""<section class="section section--linen" id="guia"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Guia de luz</span><h2 class="h-l">Quanto de luz você quer?</h2></div><p>Uma orientação geral para escolher o tecido da cortina. Na loja você vê e toca cada um.</p></div>
  <div class="lightguide reveal-stagger">
    <div class="lg"><div class="lg__bar"><i style="width:10%"></i></div><h3>Luz total</h3><p>Voil liso e glacê. Leves e translúcidos: decoram e filtram o sol, mas não dão privacidade à noite.</p></div>
    <div class="lg"><div class="lg__bar"><i style="width:35%"></i></div><h3>Luz filtrada</h3><p>Voil suíço, trabalhado e bordado, linho sintético. Suavizam a claridade e dão mais privacidade.</p></div>
    <div class="lg"><div class="lg__bar"><i style="width:65%"></i></div><h3>Pouca luz</h3><p>Jacquard, tecido decoração e veludo. Encorpados, reduzem bastante a luz e a visão de fora.</p></div>
    <div class="lg"><div class="lg__bar"><i style="width:92%"></i></div><h3>Escurecer</h3><p>Blackout 70% de vedação, sozinho, como forro ou como segunda cortina atrás do voil.</p></div>
  </div>
  <p class="small muted" style="margin-top:14px">Mesmo com blackout, pode entrar luz pelas laterais e por cima da cortina. Por isso indicamos sobra lateral e trilho perto do teto.</p>
</div></section>"""
    cmb = f"""<section class="section section--linen" id="cama-mesa-banho"><div class="wrap split">
  <div class="split__img reveal"><img src="{img('2025/04/Imagem-do-WhatsApp-de-2025-04-04-as-10.27.01_395bcbdf.jpg')}" alt="Rolos de tecido percal" loading="lazy" width="1600" height="1200"></div>
  <div class="reveal"><span class="eyebrow">Na loja</span><h2 class="h-l" style="margin:12px 0 16px">Cama, mesa e banho</h2>
  <p class="lead">Além dos tecidos a metro, a loja tem produtos de cama, mesa e banho e plásticos para mesa. O estoque muda com frequência: pergunte pelo que você procura e mandamos fotos.</p>
  <div class="phero__ctas"><a class="btn" href="cama-mesa-banho.html">Ver cama, mesa e banho {ic("arrow")}</a><a class="btn btn--wa" data-wa-msg="Olá! Quero saber o que vocês têm de cama, mesa e banho.">{ic("wa")} Perguntar no WhatsApp</a></div></div>
</div></section>"""
    listagem("tecidos.html", "tecidos", "Tecidos",
             f"{len(CAT['tecidos']['itens'])} tipos de tecido a metro: para cortina, decoração, roupas, artesanato e mesa. Cores e estampas variam conforme o estoque.",
             "Filtrar tecidos (ex.: voil, blackout)", intro_extra=guia, depois=cmb)

def acessorios():
    intro = f"""<section class="section section--tight"><div class="wrap">
  <div class="grid grid--3">
    <div class="lg"><span class="eyebrow eyebrow--plain">Trilho suíço</span><h2 class="h-m">Discreto e silencioso</h2><p>Fica quase invisível no teto. Obrigatório no modelo wave e ótimo para voil + blackout no duplo.</p><a class="link" href="acessorios.html?grupo=Trilho+su%C3%AD%C3%A7o#itens">Ver trilhos {ic("arrow")}</a></div>
    <div class="lg"><span class="eyebrow eyebrow--plain">Varão</span><h2 class="h-m">Aparece e decora</h2><p>19 mm para cortinas leves e médias, 28 mm para tecidos pesados. Combina com ilhós e argolas.</p><a class="link" href="acessorios.html?grupo=Var%C3%B5es#itens">Ver varões {ic("arrow")}</a></div>
    <div class="lg"><span class="eyebrow eyebrow--plain">Não sabe qual?</span><h2 class="h-m">O simulador escolhe junto</h2><p>Ele só mostra os trilhos que combinam com o modelo e o número de camadas da sua cortina.</p><a class="link" href="orcamento.html#simulador">Abrir simulador {ic("arrow")}</a></div>
  </div>
</div></section>"""
    listagem("acessorios.html", "acessorios", "Acessórios para cortina",
             "Trilho suíço, varões de 19 e 28 mm, suportes de parede e teto e aviamentos para confecção.",
             "Filtrar acessórios (ex.: 28 mm)", intro_extra=intro, cortina=True)

def junina():
    r = ""
    itens = CAT["junina"]["itens"]
    count, cards = {}, ""
    grupos = {}
    for nome, im, g in itens:
        count[nome] = count.get(nome, 0) + 1
    seen = {}
    last = None
    for n, (nome, im, g) in enumerate(itens):
        seen[nome] = seen.get(nome, 0) + 1
        label = nome + (f" · modelo {seen[nome]:02d}" if count[nome] > 1 else "")
        grupos[g] = grupos.get(g, 0) + 1
        if g != last:
            tot = sum(1 for x in itens if x[2] == g)
            cards += f'<h2 class="group-title" data-g="{e(g)}">{e(g)} <small>{tot} itens</small></h2>'
            last = g
        cards += f"""<article class="card" data-g="{e(g)}" data-busca="{e(label + ' ' + g)}" id="j-{n}">
  <div class="card__img" style="aspect-ratio:1"><img src="{img(im)}" alt="{e(label)}" loading="lazy" decoding="async" width="500" height="500"></div>
  <div class="card__body"><h3 class="card__title" style="font-size:1.12rem">{e(label)}</h3>
    <div class="card__foot"><a class="card__sim" data-wa-msg="{e('Olá! Tenho interesse no item da coleção Festa Junina: ' + label + '. Tem disponível?')}">Perguntar</a><button type="button" class="card__add" data-add-produto data-id="junina-{n}" data-nome="{e(label)}" data-cat="Festa Junina" data-img="{im}" data-url="festa-junina.html#j-{n}">{ic("plus")}<span>Orçamento</span></button></div>
  </div></article>"""
    cards += '<p class="empty" hidden>Nada encontrado com esse filtro.</p>'
    trail = [("Início", "index.html"), ("Festa Junina", None)]
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <span class="badge" style="margin-top:14px">Coleção sazonal · maio a julho</span>
  <h1>Festa Junina</h1>
  <p class="lead">Roupas infantis e adultas, chapéus, laços, enfeites e tecidos juninos como chita, tricoline e juta. Fora da temporada, consulte o estoque pelo WhatsApp.</p>
</div></section>
<section class="section section--tight"><div class="wrap">
  {filtros('#lista-junina', list(grupos.items()), 'Filtrar coleção (ex.: vestido)')}
  <div class="grid" id="lista-junina">{cards}</div>
</div></section>
{cta_band(r, "Vai fazer arraiá?", "Monte sua lista com roupas, enfeites e tecidos e mande tudo de uma vez pelo WhatsApp.")}"""
    page("festa-junina.html", "Coleção Festa Junina", "Roupas juninas infantis e adultas, chapéus, enfeites e tecidos juninos (chita, tricoline, juta) na Mil Tecidos, em Curitiba.",
         body, cur="festa-junina.html", jsonld=[crumbs_ld(trail)], og_img=itens[50][1])

def orcamento():
    r = ""
    trail = [("Início", "index.html"), ("Monte sua cortina", None)]
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Monte sua cortina</h1>
  <p class="lead">Escolha medidas, modelo, tecido, forro e trilho em 6 passos e veja o desenho da sua cortina. Depois é só enviar para a loja pelo WhatsApp: quem atender confere tudo com você e passa valores e prazo.</p>
  <div class="phero__ctas"><button type="button" class="btn btn--ghost btn--sm" data-open-lista>{ic("list")}<span>Ver minha lista (<span data-qcount>0</span>)</span></button><a class="btn btn--ghost btn--sm" href="como-medir.html">{ic("ruler")} Como medir</a></div>
</div></section>
<section class="section section--tight" id="simulador"><div class="wrap">{simulador_html(r, "1")}</div></section>
<section class="section section--tight noprint"><div class="wrap"><div class="grid grid--3">
  <div class="lg">{ic("ruler").replace('<svg', '<svg style="width:30px;height:30px;color:var(--red)"')}<h2>Não tem a medida?</h2><p>São quatro medidas com a trena. Siga o guia <a class="red" href="como-medir.html">Como medir</a>.</p></div>
  <div class="lg">{ic("list").replace('<svg', '<svg style="width:30px;height:30px;color:var(--red)"')}<h2>Mais de uma janela?</h2><p>Adicione cada cortina à lista, mude as medidas e adicione a próxima.</p></div>
  <div class="lg">{ic("chat").replace('<svg', '<svg style="width:30px;height:30px;color:var(--red)"')}<h2>Prefere conversar?</h2><p><a class="red" data-wa-msg="Olá! Quero ajuda para escolher minha cortina.">Fale com a loja no WhatsApp</a> e mande uma foto da janela.</p></div>
</div></div></section>"""
    page("orcamento.html", "Monte sua cortina",
         "Monte sua cortina sob medida: medidas da parede e da janela, modelo, tecido, forro, barra e trilho. Veja o desenho e envie para a loja pelo WhatsApp.",
         body, cur="orcamento.html", scripts=("app", "simulador"), jsonld=[crumbs_ld(trail)], body_class="page-sim")

def como_medir():
    r = ""
    trail = [("Início", "index.html"), ("Como medir", None)]
    d1 = """<svg viewBox="0 0 420 300" role="img" aria-label="Medindo a largura e a altura da parede"><rect x="40" y="20" width="340" height="230" fill="#f3eee6" stroke="#d9d3c8"/><rect x="40" y="250" width="340" height="26" fill="#c79d73"/><rect x="150" y="80" width="120" height="100" fill="#d7ebf7" stroke="#cfc8bd" stroke-width="4"/><line x1="210" y1="80" x2="210" y2="180" stroke="#fff" stroke-width="4"/><g stroke="#dc1f27" stroke-width="2.5"><line x1="40" y1="292" x2="380" y2="292"/><line x1="40" y1="285" x2="40" y2="299"/><line x1="380" y1="285" x2="380" y2="299"/><line x1="20" y1="20" x2="20" y2="250"/><line x1="13" y1="20" x2="27" y2="20"/><line x1="13" y1="250" x2="27" y2="250"/></g><text x="210" y="288" text-anchor="middle" font-size="15" font-weight="700" fill="#dc1f27" font-family="sans-serif">largura da parede</text><text transform="translate(34 135) rotate(-90)" text-anchor="middle" font-size="15" font-weight="700" fill="#dc1f27" font-family="sans-serif">altura</text></svg>"""
    d2 = """<svg viewBox="0 0 420 300" role="img" aria-label="Sobra lateral e altura do trilho"><rect x="20" y="20" width="380" height="250" fill="#f3eee6" stroke="#d9d3c8"/><rect x="150" y="90" width="120" height="100" fill="#d7ebf7" stroke="#cfc8bd" stroke-width="4"/><rect x="110" y="40" width="200" height="6" rx="3" fill="#9e978c"/><path d="M112 46h60c-4 70-2 150 4 222h-64z" fill="#efe6d6" stroke="#d6c9b2"/><path d="M308 46h-60c4 70 2 150-4 222h64z" fill="#efe6d6" stroke="#d6c9b2"/><g stroke="#dc1f27" stroke-width="2.5"><line x1="110" y1="210" x2="150" y2="210"/><line x1="270" y1="210" x2="310" y2="210"/><line x1="330" y1="46" x2="330" y2="90"/></g><text x="130" y="232" text-anchor="middle" font-size="13" font-weight="700" fill="#dc1f27" font-family="sans-serif">15–20 cm</text><text x="290" y="232" text-anchor="middle" font-size="13" font-weight="700" fill="#dc1f27" font-family="sans-serif">15–20 cm</text><text x="340" y="72" font-size="13" font-weight="700" fill="#dc1f27" font-family="sans-serif">10–20 cm</text></svg>"""
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Como medir para cortina</h1>
  <p class="lead">Quatro medidas e alguns cuidados para acertar o tamanho da sua cortina.</p>
</div></section>
<section class="section"><div class="wrap">
  <div class="split">
    <div class="reveal" style="background:#fff;border:1px solid var(--line);border-radius:var(--r-l);padding:20px">{d1}</div>
    <div class="reveal prose"><span class="eyebrow">Passo 1 e 2</span><h2 class="h-m" style="margin:10px 0 12px">Parede e janela</h2>
      <ol><li><b>Largura da parede:</b> de canto a canto, com trena de metal e em metros (ex.: 3,20).</li><li><b>Altura:</b> do chão ao teto, em dois pontos. Use a menor medida.</li><li><b>Janela:</b> largura e altura do vão, contando o batente.</li></ol>
      <p class="muted">Se houver sanca, cortineiro ou rebaixo de gesso, meça a partir dele.</p></div>
  </div>
  <div class="split" style="margin-top:clamp(40px,6vw,80px)">
    <div class="reveal prose"><span class="eyebrow">Passo 3 e 4</span><h2 class="h-m" style="margin:10px 0 12px">Sobras e altura do trilho</h2>
      <ul><li><b>Sobra lateral:</b> deixe de 15 a 20 cm para cada lado da janela, para a cortina não tampar o vidro quando aberta e vedar melhor a luz.</li><li><b>Altura do trilho:</b> no teto ou de 10 a 20 cm acima da janela. Quanto mais perto do teto, mais alto o ambiente parece.</li><li><b>Até o chão:</b> a cortina fica cerca de 1 cm acima do piso.</li></ul>
      <p><a class="btn" href="orcamento.html#simulador">{ic("calc")} Colocar no simulador</a></p></div>
    <div class="reveal" style="background:#fff;border:1px solid var(--line);border-radius:var(--r-l);padding:20px">{d2}</div>
  </div>
</div></section>
<section class="section section--linen"><div class="wrap wrap--narrow"><div class="notice">{ic("info")}<p>Na dúvida, mande uma foto da janela com a trena aparecendo pelo <a class="red" data-wa-msg="Olá! Vou mandar a foto e as medidas da minha janela para um orçamento.">WhatsApp</a>. A equipe confere com você antes de cortar o tecido.</p></div></div></section>"""
    page("como-medir.html", "Como medir para cortina", "Guia simples para medir parede e janela, calcular sobras e escolher a altura do trilho da sua cortina sob medida.",
         body, cur="cortinas-sob-medida.html", jsonld=[crumbs_ld(trail)])

def sobre():
    r = ""
    trail = [("Início", "index.html"), ("Sobre", None)]
    P = CAT["projetos"]["itens"]
    valores = [("Supere suas expectativas", "Produtos de alto padrão, acabamento impecável e muita variedade para escolher."),
               ("Atenção aos detalhes", "Um atendimento próximo, que conquista a confiança dos clientes."),
               ("Profissionais especializados", "Equipe pronta para orientar na escolha do tecido, do modelo e do trilho."),
               ("Atendimento pelo WhatsApp", "Atendimento rápido e direto, com fotos dos tecidos e das cores.")]
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Uma loja de família há {ANOS} anos</h1>
  <p class="lead">A Mil Tecidos é referência em tecidos e cortinas em {LOJA['cidade']}.</p>
</div></section>
<section class="section"><div class="wrap split">
  <div class="split__img reveal"><img src="{img(P[3]['img'])}" alt="Cortina sob medida em tom areia" loading="lazy" width="1280" height="960"><div class="split__badge"><b>{ANOS}</b><span>anos</span></div></div>
  <div class="reveal prose lead">
    <span class="eyebrow">Nossa história</span>
    <h2 class="h-l" style="margin:12px 0 18px">Do sonho do Sr. Valdemar às mãos das filhas</h2>
    <p>A Mil Tecidos nasceu do sonho do Sr. Valdemar. Desde então, a tradição é levada adiante pelas filhas, com o mesmo compromisso de qualidade e bom atendimento.</p>
    <p>Oferecemos uma grande variedade de tecidos para você e para a sua casa. Confeccionamos cortinas sob medida, com acabamento caprichado, e trabalhamos com cortinas prontas, varões, trilho suíço, cama, mesa e banho e plásticos para mesa.</p>
    <p><b>Somos a loja que veste a sua casa, com tradição e bom gosto.</b></p>
  </div>
</div></section>
<section class="section section--linen"><div class="wrap">
  <div class="shead shead--center"><span class="eyebrow eyebrow--plain">Por que a Mil Tecidos</span><h2 class="h-l">Tradição, qualidade e atendimento</h2></div>
  <div class="steps reveal-stagger">{''.join(f'<div class="step"><h3>{e(t)}</h3><p>{e(d)}</p></div>' for t, d in valores)}</div>
</div></section>
<section class="section"><div class="wrap">{visita(r)}</div></section>
{cta_band(r)}"""
    page("sobre.html", "Sobre a Mil Tecidos", f"Loja de família em {LOJA['cidade']} há {ANOS} anos: tecidos, cortinas sob medida, cortinas prontas e acessórios.",
         body, cur="sobre.html", jsonld=[crumbs_ld(trail), LOCAL_LD])

def contato():
    r = ""
    trail = [("Início", "index.html"), ("Contato", None)]
    body = f"""
<section class="phero"><div class="wrap">
  {crumbs(r, trail)}
  <h1>Fale com a Mil Tecidos</h1>
  <p class="lead">O jeito mais rápido é o WhatsApp: mande foto da janela, medidas ou o tecido que você procura.</p>
  <div class="phero__ctas"><a class="btn btn--wa" data-wa-msg="Olá! Vim pelo site da Mil Tecidos.">{ic("wa")} Chamar no WhatsApp</a><a class="btn btn--ghost" href="tel:{LOJA['telefoneLink']}">{ic("phone")} {LOJA['telefone']}</a></div>
</div></section>
<section class="section"><div class="wrap">
  <div class="split" style="align-items:start">
    <form class="lg" data-form-wa style="gap:14px">
      <h2 class="h-m">Envie uma mensagem</h2>
      <p class="muted small">Ao enviar, abrimos o WhatsApp com a sua mensagem pronta. Nada fica salvo no site.</p>
      <label class="field"><span>Nome</span><span class="input"><input name="nome" required autocomplete="name"></span></label>
      <label class="field"><span>Assunto</span><span class="input"><select name="assunto"><option>Cortina sob medida</option><option>Cortina pronta</option><option>Tecidos</option><option>Acessórios</option><option>Outro assunto</option></select></span></label>
      <label class="field"><span>Mensagem</span><textarea class="textarea" name="mensagem" required placeholder="Conte o que você precisa"></textarea></label>
      <button class="btn btn--wa" type="submit">{ic("wa")} Enviar pelo WhatsApp</button>
      <p class="small muted">Prefere e-mail? <a class="red" href="mailto:{LOJA['email']}">{LOJA['email']}</a></p>
    </form>
    <div class="lg" style="gap:22px;align-content:start">
      <h2 class="h-m">Atendimento</h2>
      <ul class="contact-list">
        <li><a data-wa-msg="Olá! Vim pelo site da Mil Tecidos.">{ic("wa")}<span><small>WhatsApp</small>{LOJA['whatsappExibicao']}</span></a></li>
        <li><a href="tel:{LOJA['telefoneLink']}">{ic("phone")}<span><small>Telefone</small>{LOJA['telefone']}</span></a></li>
        <li><a href="mailto:{LOJA['email']}">{ic("mail")}<span><small>E-mail</small>{LOJA['email']}</span></a></li>
        <li><a href="{LOJA['instagram']}" target="_blank" rel="noopener">{ic("insta")}<span><small>Instagram</small>{LOJA['instagramUser']}</span></a></li>
        <li><a href="{LOJA['mapa']}" target="_blank" rel="noopener">{ic("pin")}<span><small>Endereço</small>{e(LOJA['endereco'])} · {e(LOJA['bairro'])}, {e(LOJA['cidade'])}-{LOJA['uf']}</span></a></li>
      </ul>
      {hrs_tabela()}
    </div>
  </div>
</div></section>
<section class="section section--tight" style="padding-top:0"><div class="wrap"><div class="visit" style="grid-template-columns:1fr"><div class="visit__map" style="min-height:420px"><button type="button" data-mapa="{LOJA['mapaEmbed']}">{ic("pin")}<span>Ver mapa da loja</span><small class="muted" style="font-family:var(--body);font-weight:400;font-size:.85rem">O mapa só carrega quando você clicar</small></button></div></div></div></section>"""
    page("contato.html", "Contato e endereço", f"Endereço, telefone e WhatsApp da Mil Tecidos: {LOJA['endereco']}, {LOJA['bairro']}, {LOJA['cidade']}-{LOJA['uf']}.",
         body, cur="contato.html", jsonld=[crumbs_ld(trail), LOCAL_LD])

def privacidade():
    r = ""
    trail = [("Início", "index.html"), ("Política de privacidade", None)]
    body = f"""
<section class="phero"><div class="wrap">{crumbs(r, trail)}<h1>Política de privacidade</h1><p class="lead">Como este site trata as suas informações.</p></div></section>
<section class="section"><div class="wrap wrap--narrow prose">
<h2>O que o site guarda</h2>
<p>Este site não tem cadastro nem login. A lista de orçamento fica salva apenas no seu navegador (armazenamento local), para você não perder o que montou. As escolhas do simulador ficam no endereço da página, para você poder guardar ou compartilhar o link. Você pode apagar tudo pelo botão “Limpar lista” ou limpando os dados do navegador.</p>
<h2>Quando você envia uma mensagem</h2>
<p>Os formulários e o simulador não enviam dados para um servidor da loja. Eles abrem o WhatsApp ou o seu aplicativo de e-mail com a mensagem pronta. A partir daí, a conversa segue as políticas do WhatsApp ou do seu provedor de e-mail, e a Mil Tecidos usa os dados que você enviar apenas para responder e fazer o seu orçamento.</p>
<h2>Serviços de terceiros</h2>
<p>O site carrega fontes do Google Fonts. O mapa do Google só é carregado se você clicar em “Ver mapa da loja”. Esses serviços podem registrar o acesso conforme as próprias políticas.</p>
<h2>Seus direitos</h2>
<p>Para pedir acesso, correção ou exclusão de dados que você nos enviou, fale com a loja pelo e-mail <a class="red" href="mailto:{LOJA['email']}">{LOJA['email']}</a>.</p>
<p class="small muted">Atualizada em {HOJE.strftime('%d/%m/%Y')}.</p>
</div></section>"""
    page("politica-de-privacidade.html", "Política de privacidade", "Como o site da Mil Tecidos trata as suas informações.", body, jsonld=[crumbs_ld(trail)])

def nao_encontrada():
    body = f"""<section class="section"><div class="wrap wrap--narrow" style="text-align:center">
  <span class="eyebrow eyebrow--plain">Erro 404</span><h1 class="h-xl" style="margin:12px 0 16px">Essa página saiu do varão</h1>
  <p class="lead" style="margin-inline:auto">Não encontramos o endereço. Tente a busca ou volte para o início.</p>
  <div class="phero__ctas" style="justify-content:center"><a class="btn" href="index.html">Ir para o início</a><button type="button" class="btn btn--ghost" data-open-busca>{ic("search")} Buscar no site</button></div>
</div></section>"""
    page("404.html", "Página não encontrada", "Página não encontrada.", body, noindex=True)

def produto(ck, it):
    r = "../"
    url = f"produto/{it['id']}.html"
    cat_nome = CAT_LABEL[ck]
    trail = [("Início", "index.html"), (cat_nome, CAT_PAGE[ck]), (it["nome"], None)]
    g = it.get("grupo", CAT[ck]["nome"])
    specs = [("Categoria", cat_nome), ("Grupo", g)]
    extra = ""
    if ck == "tecidos":
        specs.append(("Venda", "A metro"))
        rolo = SIM["tecidos"].get(it.get("simular", {}).get("tecido", ""), {}).get("rolo")
        if rolo: specs.append(("Largura do rolo (referência)", f"{rolo:.2f} m".replace(".", ",")))
        specs.append(("Cores e estampas", "Variam conforme o estoque"))
        if it.get("luz"):
            meter = lambda l, v: f'<span class="meter"><span>{l}</span><i>{"".join(f"<b class={chr(34)}on{chr(34)}></b>" if i <= v else "<b></b>" for i in range(1, 6))}</i></span>'
            extra = f'<div style="display:grid;gap:6px;margin-top:18px">{meter("Passa luz", it["luz"])}{meter("Privacidade", it["privacidade"])}</div>'
    elif ck == "prontas":
        specs += [("Entrega", "Pronta-entrega"), ("Tamanhos e cores", "Consulte a disponibilidade")]
    elif ck == "acessorios":
        specs.append(("Venda", "Unidade ou kit"))
    elif ck == "modelos":
        key = it["simular"]["modelo"]; m = SIM["modelos"][key]
        specs += [("Indicado para", it["indicado"]), ("Tecido (franzido)", f"cerca de {str(m['fator']).replace('.', ',')}× a largura da cortina"), ("Trilho", {"suico": "Trilho suíço", "varao": "Varão", None: "Trilho suíço ou varão"}[m["trilho"]])]
    elif ck == "acabamentos":
        specs.append(("Onde vai", "Na barra (parte de baixo) da cortina"))
    notice = {
        "tecidos": "As fotos mostram rolos da loja. Peça fotos das cores disponíveis pelo WhatsApp antes de ir.",
        "modelos": "Confeccionamos com tecidos e acessórios comprados na nossa loja.",
        "acabamentos": "Escolha o acabamento no passo 4 do simulador.",
        "prontas": "Adicione ao orçamento e a loja confirma tamanhos, cores e valores.",
        "acessorios": "Não sabe se combina com o seu trilho ou varão? Mande uma foto pelo WhatsApp.",
    }[ck]
    sim = it.get("simular")
    simbtn = f'<a class="btn btn--dark" href="{sim_url(r, sim)}">{ic("calc")} Montar cortina com {"este modelo" if ck == "modelos" else "este item"}</a>' if sim else ""
    related = [x for x in CAT[ck]["itens"] if x["id"] != it["id"] and x.get("grupo") == it.get("grupo")]
    related = (related + [x for x in CAT[ck]["itens"] if x["id"] != it["id"] and x not in related])[:4]
    contain = ck in CONTAIN
    body = f"""
<div class="wrap" style="padding-top:20px">{crumbs(r, trail)}</div>
<div class="wrap pdp">
  <div class="pdp__media"><div class="pdp__img{' pdp__img--contain' if contain else ''}"><img src="{img(it['img'])}" alt="{e(it['nome'])}" width="900" height="900" fetchpriority="high"></div></div>
  <div>
    <span class="eyebrow">{e(g)}</span>
    <h1>{e(it['nome'])}</h1>
    <p class="pdp__desc">{e(it.get('desc',''))}</p>
    {extra}
    <div class="pdp__box">
      <div class="pdp__row">
        <div class="qty"><button type="button" data-step-qty="-1" data-target="#qtd" aria-label="Menos">−</button>{'<input id="qtd" value="1" inputmode="decimal" data-metro aria-label="Quantidade em metros"><span class="qty__un">m</span>' if ck == "tecidos" else '<input id="qtd" value="1" inputmode="numeric" aria-label="Quantidade">'}<button type="button" data-step-qty="1" data-target="#qtd" aria-label="Mais">+</button></div>
        <button type="button" class="btn" style="flex:1" data-add-produto data-id="{it['id']}" data-nome="{e(it['nome'])}" data-cat="{e(cat_nome)}" data-img="{it['img']}" data-url="{it['id']}.html" data-qty-from="#qtd">{ic("plus")} Adicionar ao orçamento</button>
      </div>
      {simbtn}
      <a class="btn btn--wa" data-wa-msg="{e('Olá! Tenho interesse em: ' + it['nome'] + ' (' + cat_nome + '). Podem me passar valores e disponibilidade?')}">{ic("wa")} Perguntar no WhatsApp</a>
    </div>
    <table class="specs"><tbody>{''.join(f'<tr><th>{e(a)}</th><td>{e(b)}</td></tr>' for a, b in specs)}</tbody></table>
    <div class="notice" style="margin-top:20px">{ic("info")}<p>{e(notice)}</p></div>
  </div>
</div>
<section class="section section--linen section--tight"><div class="wrap">
  <div class="shead"><div><span class="eyebrow">Veja também</span><h2 class="h-m">Mais em {e(g if related and related[0].get('grupo') == it.get('grupo') else cat_nome)}</h2></div><a class="link" href="{r}{CAT_PAGE[ck]}">Ver todos {ic("arrow")}</a></div>
  <div class="grid grid--5 rail">{''.join(card(x, ck, r) for x in related)}</div>
</div></section>"""
    page(url, it["nome"], f"{it['nome']}: {it.get('desc','')} Mil Tecidos, {LOJA['cidade']}.", body,
         cur=CAT_PAGE[ck], jsonld=[crumbs_ld(trail)], og_img=it["img"])  # sem ficha "Product": o Google acusa erro quando o produto não tem preço

# ------------------------------------------------------------------ dados para o navegador
def dados_js():
    sim_imgs = {}
    for k in SIM["tecidos"]:
        if k in ALL:
            it = ALL[k][1]; sim_imgs[k] = {"img": it["img"], "luz": it.get("luz"), "privacidade": it.get("privacidade")}
    for k, pid in {"forro-microfibra": "forro-microfibra", "forro-oxford": "forro-oxford", "blackout-forro": "blackout-70", "blackout-separado": "cortina-voil-com-blackout"}.items():
        if pid in ALL: sim_imgs["forro:" + k] = {"img": ALL[pid][1]["img"]}
    busca = [
        {"t": "Monte sua cortina (simulador)", "c": "Páginas", "u": "orcamento.html#simulador", "i": None, "k": "orcamento preco valor calcular simular medida", "f": 1},
        {"t": "Cortinas sob medida", "c": "Páginas", "u": "cortinas-sob-medida.html", "i": CAT["projetos"]["itens"][4]["img"], "k": "modelos wave prega", "f": 1},
        {"t": "Cortinas prontas", "c": "Páginas", "u": "cortinas-prontas.html", "i": CAT["prontas"]["itens"][1]["img"], "k": "pronta entrega", "f": 1},
        {"t": "Tecidos", "c": "Páginas", "u": "tecidos.html", "i": "2025/03/Imagem-do-WhatsApp-de-2025-03-23-as-18.17.04_1c1e276f.jpg", "k": "metro", "f": 1},
        {"t": "Acessórios", "c": "Páginas", "u": "acessorios.html", "i": "2025/03/Trilho-suico-duplo.jpg", "k": "trilho varao suporte", "f": 1},
        {"t": "Como medir", "c": "Páginas", "u": "como-medir.html", "i": None, "k": "medida medir janela parede", "f": 1},
        {"t": "Contato e endereço", "c": "Páginas", "u": "contato.html", "i": None, "k": "endereco telefone whatsapp horario mapa", "f": 1},
        {"t": "Festa Junina", "c": "Páginas", "u": "festa-junina.html", "i": "2025/05/CHITA-algodao.jpg", "k": "junina chita arraia"},
        {"t": "Cama, mesa e banho", "c": "Páginas", "u": "cama-mesa-banho.html", "i": IMG["percal"], "k": "lencol toalha mesa plastico", "f": 1},
        {"t": "Sobre a loja", "c": "Páginas", "u": "sobre.html", "i": None, "k": "historia valdemar"},
    ]
    for pid, (ck, it) in ALL.items():
        if not CAT[ck]["pagina"]:
            continue
        busca.append({"t": it["nome"], "c": CAT_LABEL[ck], "u": f"produto/{pid}.html", "i": it["img"], "k": f"{it.get('grupo','')} {it.get('desc','')} {palavras_busca(it)}".strip()})
    for n, (nome, im, g) in enumerate(CAT["junina"]["itens"]):
        busca.append({"t": nome, "c": "Festa Junina", "u": f"festa-junina.html#j-{n}", "i": im, "k": g})
    loja_pub = {k: LOJA[k] for k in ("nome", "whatsapp", "whatsappExibicao", "email", "endereco", "imagensBase")}
    js = ("/* gerado por build.py: não edite, edite src/dados/*.json */\n(function(M){"
          f"var B={json.dumps(BASE)};M.img=function(p){{return !p?'':/^(https?:|data:)/.test(p)?p:B+p}};"
          f"M.loja={json.dumps(loja_pub, ensure_ascii=False)};M.sim={json.dumps(SIM, ensure_ascii=False)};"
          f"M.simImgs={json.dumps(sim_imgs, ensure_ascii=False)};M.busca={json.dumps(busca, ensure_ascii=False)};"
          "})(window.MT=window.MT||{});\n")
    return js

def favicon():
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#dc1f27"/><path d="M14 48V16h8l10 14 10-14h8v32h-8V29l-10 13-10-13v19z" fill="#fff"/></svg>"""

# endereços do site antigo (WordPress) → páginas novas, para não perder visitas nem posição no Google
REDIRECTS = [("/tecidos/", "/tecidos.html"), ("/contato/", "/contato.html"), ("/fes/", "/festa-junina.html"),
             ("/festa-junina/", "/festa-junina.html"), ("/cortina/", "/cortinas-sob-medida.html"), ("/sobre-nos/", "/sobre.html"),
             ("/termos-de-uso/", "/politica-de-privacidade.html"), ("/privacy-policy/", "/politica-de-privacidade.html"), ("/home/", "/")]
HTACCESS = """# Mil Tecidos · servidor Apache (Hostinger, HostGator, Locaweb...)
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

# endereços do site antigo
""" + "\n".join(f"RedirectMatch 301 ^{a}?$ {b}" for a, b in REDIRECTS) + """

<IfModule mod_rewrite.c>
RewriteEngine On
# www.miltecidos.com.br vai para miltecidos.com.br, como no site antigo
RewriteCond %{HTTP_HOST} ^www\\.(.+)$ [NC]
RewriteRule ^ https://%1%{REQUEST_URI} [R=301,L]
# endereços sem .html (ex.: /tecidos abre tecidos.html)
RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME}.html -f
RewriteRule ^(.+?)/?$ $1.html [L]
</IfModule>

# compressão e cache (CSS/JS mudam de nome a cada build via ?v=)
<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css application/javascript image/svg+xml application/json
</IfModule>
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType text/html "access plus 0 seconds"
ExpiresByType text/css "access plus 1 year"
ExpiresByType application/javascript "access plus 1 year"
ExpiresByType image/jpeg "access plus 1 year"
ExpiresByType image/png "access plus 1 year"
ExpiresByType image/webp "access plus 1 year"
ExpiresByType image/svg+xml "access plus 1 month"
</IfModule>
"""

def conferir_ids():
    """Para o build se o JavaScript procurar um #id que não existe na página (era o defeito do botão da lista)."""
    js = (DIST / "assets/js/app.js").read_text(encoding="utf-8")
    pag = (DIST / "index.html").read_text(encoding="utf-8")
    falta = [i for i in sorted(set(re.findall(r'\$\("#([\w-]+)"\)', js))) if i != "lightbox" and f'id="{i}"' not in pag]
    if falta:
        raise SystemExit("ERRO: o app.js usa ids que não existem na página: " + ", ".join(falta))

# ------------------------------------------------------------------ build
def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    shutil.copytree(SRC / "assets", DIST / "assets", dirs_exist_ok=True)
    (DIST / "assets/js/dados.js").write_text(dados_js(), encoding="utf-8")
    for f in ("css/site.css", "js/app.js", "js/simulador.js", "js/dados.js"):
        ASSET_V[f] = hashlib.md5((DIST / "assets" / f).read_bytes()).hexdigest()[:8]
    home(); cama_mesa_banho(); sob_medida(); prontas(); tecidos(); acessorios(); junina(); orcamento(); como_medir(); sobre(); contato(); privacidade(); nao_encontrada()
    for pid, (ck, it) in ALL.items():
        if CAT[ck]["pagina"]:
            produto(ck, it)
    if (SRC / "img").exists():
        shutil.copytree(SRC / "img", DIST / "img")
    (DIST / ".htaccess").write_text(HTACCESS, encoding="utf-8")
    (DIST / "_redirects").write_text("\n".join(f"{a} {b} 301" for a, b in REDIRECTS) + "\n", encoding="utf-8")
    (DIST / "favicon.svg").write_text(favicon(), encoding="utf-8")
    (DIST / "site.webmanifest").write_text(json.dumps({"name": "Mil Tecidos", "short_name": "Mil Tecidos", "start_url": "./", "display": "standalone",
        "background_color": "#ffffff", "theme_color": "#dc1f27", "icons": [{"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml"}]}, ensure_ascii=False), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOM}/sitemap.xml\n", encoding="utf-8")
    urls = "".join(f"<url><loc>{DOM}/{'' if p == 'index.html' else p}</loc><lastmod>{HOJE.isoformat()}</lastmod></url>" for p in PAGES if p != "404.html")
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    conferir_ids()
    print(f"OK: {len(PAGES)} páginas em {DIST}")

if __name__ == "__main__":
    build()
