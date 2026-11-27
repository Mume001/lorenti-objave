"""Objavljuje na Threads sve objave iz red.json kojima je doslo vrijeme.

Pravila (iz vodilje Lorenti Professional):
- tekst najvise 500 znakova, bez crtica (– i —)
- slika mora postojati u folderu slike/ i ide preko javnog linka
- Threads dozvoljava najvise jednu temu (#) po objavi
"""
import datetime as dt
import json
import os
import sys
import time

from threads import API, token, zahtjev

KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RED = os.path.join(KORIJEN, "red.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "Mume001/lorenti-objave")
GRANA = os.environ.get("GITHUB_REF_NAME", "main")
ZABRANJENO = ["–", "—"]  # en i em crtica


def javni_link(putanja):
    return f"https://raw.githubusercontent.com/{REPO}/{GRANA}/{putanja}"


def provjeri(o):
    greske = []
    tekst = o.get("tekst", "")
    if len(tekst) > 500:
        greske.append(f"tekst ima {len(tekst)} znakova, dozvoljeno 500")
    for z in ZABRANJENO:
        if z in tekst:
            greske.append("tekst ima crticu")
    if tekst.count("#") > 1:
        greske.append("Threads dozvoljava najvise jednu temu (#)")
    if o.get("tip") == "IMAGE":
        slika = o.get("slika", "")
        if not slika.startswith("slike/") or not os.path.isfile(os.path.join(KORIJEN, slika)):
            greske.append(f"slika ne postoji: {slika}")
    elif o.get("tip") != "TEXT":
        greske.append(f"nepoznat tip: {o.get('tip')}")
    if not tekst and o.get("tip") == "TEXT":
        greske.append("prazan tekst")
    return greske


def objavi(t, user_id, o):
    p = {"media_type": o["tip"], "text": o.get("tekst", ""), "access_token": t}
    if o["tip"] == "IMAGE":
        p["image_url"] = javni_link(o["slika"])
    kontejner = zahtjev("POST", f"{API}/{user_id}/threads", p)["id"]
    # Meta preporucuje kratku pauzu dok se slika obradi.
    for _ in range(12):
        time.sleep(10)
        s = zahtjev("GET", f"{API}/{kontejner}", {"fields": "status,error_message", "access_token": t})
        if s.get("status") == "FINISHED":
            break
        if s.get("status") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"kontejner {s.get('status')}: {s.get('error_message')}")
    else:
        raise RuntimeError("kontejner nije spreman ni nakon 2 minute")
    objava = zahtjev("POST", f"{API}/{user_id}/threads_publish",
                     {"creation_id": kontejner, "access_token": t})["id"]
    link = zahtjev("GET", f"{API}/{objava}", {"fields": "permalink", "access_token": t}).get("permalink", "")
    return objava, link


def main():
    with open(RED, encoding="utf-8") as f:
        red = json.load(f)
    sada = dt.datetime.now(dt.timezone.utc)
    za_objavu = [o for o in red["objave"]
                 if o.get("status") == "ceka" and dt.datetime.fromisoformat(o["kada"]) <= sada]
    if not za_objavu:
        print("Nema objava za sada.")
        return 0
    user_id = red.get("threads_user_id")
    if not user_id:
        # Sistem jos nije ukljucen: token nije provjeren i user id nije upisan.
        print(f"Ceka ukljucivanje: {len(za_objavu)} objava spremno, threads_user_id jos nije upisan.")
        return 0
    t = token()
    neuspjeh = 0
    for o in sorted(za_objavu, key=lambda x: x["kada"]):
        greske = provjeri(o)
        if greske:
            o["status"] = "greska"
            o["poruka"] = "; ".join(greske)
            print(f"[{o['id']}] ODBIJENO: {o['poruka']}")
            neuspjeh += 1
            continue
        try:
            objava, link = objavi(t, user_id, o)
            o["status"] = "objavljeno"
            o["objavljeno"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            o["threads_id"] = objava
            o["link"] = link
            print(f"[{o['id']}] Objavljeno: {link}")
        except RuntimeError as e:
            o["pokusaja"] = o.get("pokusaja", 0) + 1
            o["poruka"] = str(e)[:500]
            if o["pokusaja"] >= 3:
                o["status"] = "greska"
            print(f"[{o['id']}] GRESKA (pokusaj {o['pokusaja']}): {o['poruka']}")
            neuspjeh += 1
        # Upisujemo stanje poslije svake objave, da se nista ne objavi dvaput.
        with open(RED, "w", encoding="utf-8") as f:
            json.dump(red, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return 1 if neuspjeh else 0


if __name__ == "__main__":
    sys.exit(main())
