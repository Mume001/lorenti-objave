"""Objavljuje na Facebook i Instagram (objava + story) sve objave iz red.json kojima je doslo vrijeme.

Radi samo kad je u red.json "meta.ukljuceno" true i kad objava ima polje "meta".
Svaki kanal ima svoj status (fb, ig, fb_story, ig_story): ceka, objavljeno, greska.
Stanje se upisuje poslije svakog kanala, da se nista ne objavi dvaput.

Druga, automatska provjera slike (prva je Claudeov pregled prije ulaska u red):
JPEG, objava 1080x1350, story 1080x1920, najvise 8 MB.
"""
import datetime as dt
import json
import os
import struct
import sys
import time

from threads import zahtjev

GRAPH = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v26.0")
KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RED = os.path.join(KORIJEN, "red.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "Mume001/lorenti-objave")
GRANA = os.environ.get("GITHUB_REF_NAME", "main")
KANALI = ["ig", "fb", "ig_story", "fb_story"]
ZABRANJENO = ["–", "—"]


def javni_link(putanja):
    return f"https://raw.githubusercontent.com/{REPO}/{GRANA}/{putanja}"


def jpeg_velicina(putanja):
    """Vraca (sirina, visina) JPEG slike bez vanjskih biblioteka."""
    with open(putanja, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b:
                return None
            if b[0] in (0xC0, 0xC1, 0xC2):
                f.read(3)
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            duzina = struct.unpack(">H", f.read(2))[0]
            f.seek(duzina - 2, 1)


def provjeri_sliku(putanja, ocekivano):
    p = os.path.join(KORIJEN, putanja or "")
    if not putanja or not os.path.isfile(p):
        return [f"slika ne postoji: {putanja}"]
    greske = []
    if os.path.getsize(p) > 8 * 1024 * 1024:
        greske.append(f"{putanja} je veca od 8 MB")
    v = jpeg_velicina(p)
    if v is None:
        greske.append(f"{putanja} nije JPEG")
    elif v != ocekivano:
        greske.append(f"{putanja} je {v[0]}x{v[1]}, treba {ocekivano[0]}x{ocekivano[1]}")
    return greske


def provjeri(o):
    m = o["meta"]
    greske = []
    tekst = m.get("tekst", "")
    if not tekst:
        greske.append("prazan tekst")
    if len(tekst) > 2200:
        greske.append("tekst duzi od 2200 znakova")
    if tekst.count("#") > 30:
        greske.append("vise od 30 hashtagova")
    if any(z in tekst for z in ZABRANJENO):
        greske.append("tekst ima crticu")
    greske += provjeri_sliku(o.get("slika"), (1080, 1350))
    greske += provjeri_sliku(m.get("story"), (1080, 1920))
    return greske


def cekaj_ig(kontejner, t):
    for _ in range(18):
        time.sleep(10)
        s = zahtjev("GET", f"{GRAPH}/{kontejner}", {"fields": "status_code", "access_token": t})
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram kontejner {s.get('status_code')}")
    raise RuntimeError("Instagram kontejner nije spreman ni nakon 3 minute")


def objavi_kanal(kanal, o, cfg, t):
    m = o["meta"]
    page, ig = cfg["page_id"], cfg["ig_user_id"]
    slika, story = javni_link(o["slika"]), javni_link(m["story"])
    if kanal == "fb":
        r = zahtjev("POST", f"{GRAPH}/{page}/photos",
                    {"url": slika, "caption": m["tekst"], "published": "true", "access_token": t})
        return r.get("post_id") or r.get("id")
    if kanal == "fb_story":
        foto = zahtjev("POST", f"{GRAPH}/{page}/photos",
                       {"url": story, "published": "false", "access_token": t})["id"]
        r = zahtjev("POST", f"{GRAPH}/{page}/photo_stories", {"photo_id": foto, "access_token": t})
        return r.get("post_id") or str(r)
    if kanal == "ig":
        k = zahtjev("POST", f"{GRAPH}/{ig}/media",
                    {"image_url": slika, "caption": m["tekst"], "access_token": t})["id"]
    else:  # ig_story
        k = zahtjev("POST", f"{GRAPH}/{ig}/media",
                    {"image_url": story, "media_type": "STORIES", "access_token": t})["id"]
    cekaj_ig(k, t)
    return zahtjev("POST", f"{GRAPH}/{ig}/media_publish", {"creation_id": k, "access_token": t})["id"]


def sacuvaj(red):
    with open(RED, "w", encoding="utf-8") as f:
        json.dump(red, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    with open(RED, encoding="utf-8") as f:
        red = json.load(f)
    cfg = red.get("meta") or {}
    sada = dt.datetime.now(dt.timezone.utc)
    za_objavu = [o for o in red["objave"] if isinstance(o.get("meta"), dict)
                 and any(o["meta"].get(k) == "ceka" for k in KANALI)
                 and dt.datetime.fromisoformat(o["kada"]) <= sada]
    if not za_objavu:
        print("Facebook i Instagram: nema objava za sada.")
        return 0
    if not cfg.get("ukljuceno") or not cfg.get("page_id") or not cfg.get("ig_user_id"):
        print(f"Facebook i Instagram: ceka ukljucivanje ({len(za_objavu)} objava spremno).")
        return 0
    t = os.environ.get("META_PAGE_TOKEN", "").strip()
    if not t:
        print("GRESKA: secret META_PAGE_TOKEN_LORENTI nije postavljen.")
        return 1
    neuspjeh = 0
    for o in sorted(za_objavu, key=lambda x: x["kada"]):
        m = o["meta"]
        kasni_h = (sada - dt.datetime.fromisoformat(o["kada"])).total_seconds() / 3600
        if kasni_h > 3:
            # Objava koja kasni vise od 3 h se ne salje (4.12.2026), da ne izadje u pogresno doba dana.
            for k in KANALI:
                if m.get(k) == "ceka":
                    m[k] = "preskoceno"
            m["poruka"] = f"preskoceno: kasni {kasni_h:.1f} h"
            print(f"[{o['id']}] PRESKOCENO: kasni {kasni_h:.1f} h")
            sacuvaj(red)
            continue
        greske = provjeri(o)
        if greske:
            for k in KANALI:
                if m.get(k) == "ceka":
                    m[k] = "greska"
            m["poruka"] = "; ".join(greske)
            print(f"[{o['id']}] ODBIJENO: {m['poruka']}")
            neuspjeh += 1
            sacuvaj(red)
            continue
        for kanal in KANALI:
            if m.get(kanal) != "ceka":
                continue
            try:
                m[kanal + "_id"] = objavi_kanal(kanal, o, cfg, t)
                m[kanal] = "objavljeno"
                m[kanal + "_vrijeme"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
                print(f"[{o['id']}] {kanal}: objavljeno")
            except (RuntimeError, KeyError) as e:
                if '"code":190' in str(e) or "OAuthException" in str(e) and "access token" in str(e).lower():
                    # Token istekao ili nevazeci (4.12.2026): ne trosi pokusaje, objava ostaje "ceka".
                    m["poruka"] = "token: META_PAGE_TOKEN_LORENTI ne vazi, treba novi (Postavi Meta token)"
                    print(f"[{o['id']}] {kanal}: TOKEN NE VAZI, objava ostaje na cekanju. {str(e)[:200]}")
                    sacuvaj(red)
                    return 1
                p = m.setdefault("pokusaja", {})
                p[kanal] = p.get(kanal, 0) + 1
                m["poruka"] = f"{kanal}: {str(e)[:400]}"
                if p[kanal] >= 3:
                    m[kanal] = "greska"
                print(f"[{o['id']}] {kanal} GRESKA (pokusaj {p[kanal]}): {m['poruka']}")
                neuspjeh += 1
            sacuvaj(red)
    return 1 if neuspjeh else 0


if __name__ == "__main__":
    sys.exit(main())
