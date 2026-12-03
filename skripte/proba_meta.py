"""Proba Meta API bez javne objave (temelj, 3.12.2026).

- Facebook: slika se postavi kao NEOBJAVLJENA (published=false) pa se odmah obrise.
- Instagram: napravi se kontejner i ceka FINISHED, ali se NE objavljuje (media_publish se ne zove).
Token se nikad ne ispisuje.
"""
import json
import os
import sys
import time

from threads import zahtjev

GRAPH = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v26.0")
KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "Mume001/lorenti-objave")
SLIKA = f"https://raw.githubusercontent.com/{REPO}/main/slike/18-poklon-za-njega.jpg"


def main():
    t = os.environ.get("META_PAGE_TOKEN", "").strip()
    if not t:
        print("GRESKA: META_PAGE_TOKEN_LORENTI nije postavljen.")
        return 1
    with open(os.path.join(KORIJEN, "red.json"), encoding="utf-8") as f:
        m = json.load(f)["meta"]
    ok = True
    try:
        foto = zahtjev("POST", f"{GRAPH}/{m['page_id']}/photos",
                       {"url": SLIKA, "published": "false", "access_token": t})["id"]
        print("FB: neobjavljena slika napravljena (nije vidljiva).")
        try:
            zahtjev("DELETE", f"{GRAPH}/{foto}", {"access_token": t})
            print("FB: neobjavljena slika obrisana.")
        except RuntimeError as e:
            print("FB: brisanje neobjavljene slike nije uspjelo (ostaje nevidljiva):", str(e)[:200])
    except RuntimeError as e:
        ok = False
        print("FB GRESKA:", str(e)[:400])
    try:
        k = zahtjev("POST", f"{GRAPH}/{m['ig_user_id']}/media",
                    {"image_url": SLIKA, "caption": "proba", "access_token": t})["id"]
        stanje = ""
        for _ in range(18):
            time.sleep(10)
            stanje = zahtjev("GET", f"{GRAPH}/{k}", {"fields": "status_code", "access_token": t}).get("status_code")
            if stanje in ("FINISHED", "ERROR", "EXPIRED"):
                break
        print(f"IG: kontejner {stanje} (NIJE objavljen; istice sam za 24 h).")
        ok = ok and stanje == "FINISHED"
    except RuntimeError as e:
        ok = False
        print("IG GRESKA:", str(e)[:400])
    print("PROBA OK" if ok else "PROBA NIJE PROSLA")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())