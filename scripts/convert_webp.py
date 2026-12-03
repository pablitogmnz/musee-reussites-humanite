"""Convertit toutes les images de images/inventions/ en WebP (ffmpeg + libwebp) et met à jour images/credits.json.

Usage : python -I scripts/convert_webp.py
Les originaux convertis sont supprimés ; les .webp déjà présents sont laissés tels quels.
"""
import json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images" / "inventions"
CREDITS = ROOT / "images" / "credits.json"

ok, ko = 0, []
for src in sorted(IMG.rglob("*")):
    if not src.is_file() or src.suffix.lower() not in (".jpg", ".jpeg", ".png", ".gif", ".tif", ".tiff"):
        continue
    dest = src.with_suffix(".webp")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
                        "-frames:v", "1", "-c:v", "libwebp", "-quality", "82", "-compression_level", "6",
                        str(dest)], capture_output=True, text=True)
    if r.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
        src.unlink()
        ok += 1
    else:
        ko.append(f"{src.relative_to(ROOT)}: {r.stderr.strip()[:200]}")

credits = json.loads(CREDITS.read_text(encoding="utf-8"))
for inv in credits.values():
    for im in inv["images"]:
        p = ROOT / im["chemin"]
        if not p.exists() and p.with_suffix(".webp").exists():
            im["chemin"] = Path(im["chemin"]).with_suffix(".webp").as_posix()
CREDITS.write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"{ok} image(s) converties en WebP")
for line in ko:
    print("ÉCHEC", line)
