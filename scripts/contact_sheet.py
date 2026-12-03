"""Planches contact pour vérifier la banque d'images : une ligne par invention, images numérotées.

Usage : python -I scripts/contact_sheet.py <dossier_sortie> [ids...]
Produit sheet_01.jpg, sheet_02.jpg… (8 inventions par planche).
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
credits = json.loads((ROOT / "images" / "credits.json").read_text(encoding="utf-8"))
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
ids = sys.argv[2:] or sorted(credits)
TH, LABEL, PER = 170, 300, 8
try:
    font = ImageFont.truetype("arial.ttf", 15)
except OSError:
    font = ImageFont.load_default()

for s in range(0, len(ids), PER):
    chunk = ids[s:s + PER]
    sheet = Image.new("RGB", (LABEL + 6 * (TH + 6), len(chunk) * (TH + 8)), "white")
    d = ImageDraw.Draw(sheet)
    for r, inv in enumerate(chunk):
        y = r * (TH + 8)
        title = credits[inv]["invention"] or ""
        d.text((6, y + 6), inv, fill="black", font=font)
        for i in range(0, len(title), 34):
            d.text((6, y + 26 + i // 34 * 18), title[i:i + 34], fill="#333", font=font)
        for c, im in enumerate(credits[inv]["images"]):
            try:
                img = Image.open(ROOT / im["chemin"]).convert("RGB")
            except Exception:
                continue
            img.thumbnail((TH, TH))
            x = LABEL + c * (TH + 6)
            sheet.paste(img, (x, y))
            d.rectangle([x, y, x + 22, y + 18], fill="black")
            d.text((x + 4, y + 1), f"{c + 1:02d}", fill="white", font=font)
    sheet.save(out / f"sheet_{s // PER + 1:02d}.jpg", quality=80)
print("ok")
