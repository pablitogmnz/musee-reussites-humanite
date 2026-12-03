"""Constitue la banque d'images libres (Wikimedia Commons) pour les inventions 2006-2026.

Usage : python -I scripts/fetch_images.py [id ...]
Lit scripts/image_queries.json (liste de candidats par invention, testés dans l'ordre) :
  "commons:<recherche>"  recherche dans Commons (fichiers bitmap)
  "wp:<Titre>"           image principale de l'article Wikipédia anglais (si hébergée sur Commons)
  "file:<Nom.jpg>"       fichier Commons précis (pour forcer un choix)
Écrit images/inventions/<id>/01.jpg, 02.jpg… (jusqu'à 5) et images/credits.json.
"""
import json, re, sys, time, html, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "inventions"
CREDITS = ROOT / "images" / "credits.json"
UA = "MuseeReussitesHackathon/1.0 (projet etudiant Nuit de l'Info)"
COMMONS = "https://commons.wikimedia.org/w/api.php"
ENWP = "https://en.wikipedia.org/w/api.php"
FREE = re.compile(r"(^cc0|public domain|^pd|cc[- ]by(-sa)?[- ]\d|cc by(-sa)? \d|^attribution|gfdl|^cc by(-sa)?$)", re.I)
BAD = re.compile(r"(\bnc\b|\bnd\b|non-commercial|noncommercial|fair use|non-free)", re.I)


def get(url, params, binary=False):
    q = url + "?" + urllib.parse.urlencode(params) if params else url
    for attempt in range(4):
        try:
            req = urllib.request.Request(q, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if binary else json.loads(data)
        except urllib.error.HTTPError as e:  # 429 = limite de débit Wikimedia
            last = e
            time.sleep((30 if e.code == 429 else 3) * (attempt + 1))
        except Exception as e:  # réseau
            last = e
            time.sleep(3 * (attempt + 1))
    raise last


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def describe(page):
    ii = (page.get("imageinfo") or [None])[0]
    if not ii:
        return None
    m = ii.get("extmetadata", {})
    lic = clean(m.get("LicenseShortName", {}).get("value", ""))
    if not lic or BAD.search(lic) or not FREE.search(lic):
        return None
    if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
        return None
    if ii.get("width", 0) < 640:
        return None
    return {
        "fichier": page["title"],
        "page": ii.get("descriptionurl"),
        "url": ii.get("thumburl") or ii.get("url"),
        "largeur_originale": ii.get("width"),
        "hauteur_originale": ii.get("height"),
        "auteur": clean(m.get("Artist", {}).get("value", "")) or "Inconnu",
        "licence": lic,
        "licence_url": m.get("LicenseUrl", {}).get("value", ""),
        "credit": clean(m.get("Credit", {}).get("value", "")),
        "description": clean(m.get("ImageDescription", {}).get("value", ""))[:300],
    }


II = {"prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1280, "format": "json"}


def commons_files(titles):
    r = get(COMMONS, {"action": "query", "titles": "|".join(titles), **II})
    pages = r.get("query", {}).get("pages", {}).values()
    by = {p["title"]: p for p in pages}
    return [describe(by[t]) for t in titles if t in by]


def from_search(q):
    r = get(COMMONS, {"action": "query", "generator": "search", "gsrnamespace": 6,
                      "gsrsearch": q + " filetype:bitmap", "gsrlimit": 10, **II})
    pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    return [d for d in map(describe, pages) if d]


def from_wp(title):
    r = get(ENWP, {"action": "query", "titles": title, "prop": "pageimages", "piprop": "name",
                   "redirects": 1, "format": "json"})
    for p in r.get("query", {}).get("pages", {}).values():
        if p.get("pageimage"):
            return [d for d in commons_files(["File:" + p["pageimage"]]) if d]
    return []


def candidates(spec):
    kind, _, val = spec.partition(":")
    if kind == "commons":
        return from_search(val)
    if kind == "wp":
        return from_wp(val)
    if kind == "file":
        return [d for d in commons_files(["File:" + val.removeprefix("File:")]) if d]
    raise ValueError(spec)


PER_INV = 6      # images max par invention
MIN_INV = 4      # en dessous, on reprend des résultats secondaires


def norm(name):
    """Clé de dédoublonnage : retire extension, parenthèses, chiffres et mots de recadrage."""
    n = name.lower().removeprefix("file:").rsplit(".", 1)[0]
    n = re.sub(r"\(.*?\)|\[.*?\]", " ", n)
    n = re.sub(r"(cropped|crop|edit\d*|edited|version|v\d+|img|dsc|jpg|png)", " ", n)
    n = re.sub(r"[\d_\-–,.']+", " ", n)
    return " ".join(n.split())


def similar(k, keys):
    """Vrai si k ressemble trop à une clé déjà prise (mêmes mots à 75 % ou plus)."""
    a = set(k.split())
    for other in keys:
        b = set(other.split())
        if k == other or (a and b and len(a & b) / len(a | b) >= 0.75):
            return True
    return False


def fetch_one(inv_id, specs, titre):
    """Une image par facette (requête) pour varier les angles, puis complète si besoin."""
    picked, keys, spare = [], set(), []

    def take(d, spec):
        k = norm(d["fichier"])
        if d["fichier"] in {p["fichier"] for p in picked} or similar(k, keys) or len(picked) >= PER_INV:
            return False
        keys.add(k); picked.append({**d, "requete": spec})
        return True

    for spec in specs:
        try:
            c = candidates(spec)
            time.sleep(1)
        except Exception as e:
            print(f"  ! {inv_id} {spec}: {e}", flush=True)
            continue
        took = False
        for d in c:
            if not took:
                took = take(d, spec)
            else:
                spare.append((d, spec))
        if spec.startswith("file:"):
            continue
    for d, spec in spare:
        if len(picked) >= MIN_INV:
            break
        take(d, spec)
    folder = OUT / inv_id
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*"):
        old.unlink()
    out = []
    for n, d in enumerate(picked, 1):
        ext = Path(urllib.parse.urlparse(d["url"]).path).suffix.lower() or ".jpg"
        dest = folder / f"{n:02d}{ext}"
        try:
            dest.write_bytes(get(d["url"], None, binary=True))
            time.sleep(1.5)
        except Exception as e:
            print(f"  ! {inv_id} téléchargement {d['fichier']}: {e}", flush=True)
            continue
        out.append({**d, "chemin": f"images/inventions/{inv_id}/{dest.name}"})
    print(f"{'OK' if out else 'XX'} {inv_id} {len(out)} image(s) - {titre}", flush=True)
    return {"invention": titre, "images": out}


def main():
    from concurrent.futures import ThreadPoolExecutor
    queries = json.loads((ROOT / "scripts" / "image_queries.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data" / "musee_data.json").read_text(encoding="utf-8"))
    titres = {i["id"]: i["titre"] for i in data["inventions"]}
    credits = json.loads(CREDITS.read_text(encoding="utf-8")) if CREDITS.exists() else {}
    credits = {k: v for k, v in credits.items() if isinstance(v, dict) and "images" in v}
    only = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.*"):   # ancien format : une image à plat par invention
        f.unlink()
    todo = [(k, v) for k, v in queries.items() if not only or k in only]
    with ThreadPoolExecutor(max_workers=1) as ex:
        for inv_id, res in zip([k for k, _ in todo],
                               ex.map(lambda kv: fetch_one(kv[0], kv[1], titres.get(kv[0])), todo)):
            credits[inv_id] = res
            CREDITS.write_text(json.dumps(dict(sorted(credits.items())), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
