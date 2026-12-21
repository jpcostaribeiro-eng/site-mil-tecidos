#!/usr/bin/env python3
"""
Baixa todas as fotos usadas no site, reduz o tamanho e grava em src/img/.
Depois troca "imagensBase" em src/dados/loja.json para "/img/" e roda o build.

Use ANTES de desligar o WordPress antigo, enquanto as fotos ainda estão online:
    pip install pillow          (opcional, para comprimir; sem ele só baixa)
    python tools/otimizar-imagens.py
    python build.py
"""
import json, re, sys, urllib.request
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DADOS = ROOT / "src" / "dados"
DEST = ROOT / "src" / "img"
loja = json.loads((DADOS / "loja.json").read_text(encoding="utf-8"))
base = loja["imagensBase"]
if not base.startswith("http"):
    sys.exit("imagensBase já é local (" + base + "). Nada a fazer.")

texto = "".join((DADOS / n).read_text(encoding="utf-8") for n in ("catalogo.json", "simulador.json", "loja.json"))
caminhos = sorted(set(re.findall(r'"(\d{4}/\d{2}/[^"]+\.(?:jpe?g|png|webp))"', texto, re.I)))
build_py = (ROOT / "build.py").read_text(encoding="utf-8")
caminhos = sorted(set(caminhos) | set(re.findall(r'"(\d{4}/\d{2}/[^"]+\.(?:jpe?g|png|webp))"', build_py, re.I)))
print(f"{len(caminhos)} imagens encontradas")

try:
    from PIL import Image
except ImportError:
    Image = None
    print("Pillow não instalado: as imagens serão só baixadas, sem compressão.")

total_antes = total_depois = 0
for i, c in enumerate(caminhos, 1):
    destino = DEST / c
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(base + c, headers={"User-Agent": "Mozilla/5.0"})
        dados = urllib.request.urlopen(req, timeout=30).read()
    except Exception as e:
        print(f"[{i}] ERRO {c}: {e}")
        continue
    total_antes += len(dados)
    if Image:
        im = Image.open(BytesIO(dados))
        lim = 1400
        if max(im.size) > lim:
            im.thumbnail((lim, lim), Image.LANCZOS)
        out = BytesIO()
        if c.lower().endswith((".jpg", ".jpeg")):
            im.convert("RGB").save(out, "JPEG", quality=80, progressive=True, optimize=True)
        elif c.lower().endswith(".png"):
            im.save(out, "PNG", optimize=True)
        else:
            im.save(out, "WEBP", quality=80)
        novo = out.getvalue()
        dados = novo if len(novo) < len(dados) else dados
    destino.write_bytes(dados)
    total_depois += len(dados)
    print(f"[{i}/{len(caminhos)}] {c}")

print(f"Pronto: {total_antes/1e6:.1f} MB → {total_depois/1e6:.1f} MB em {DEST}")
print('Agora mude "imagensBase" em src/dados/loja.json para "/img/" e rode: python build.py')
