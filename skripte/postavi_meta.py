"""Od dugog korisnickog tokena (META_USER_TOKEN) pravi trajni token stranice Lorenti Professional.

- trazi stranicu ciji naziv sadrzi "Lorenti" i njen Instagram poslovni nalog
- token stranice upisuje u datoteku (NOVI_TOKEN_DATOTEKA), workflow ga stavlja u secret
- page_id i ig_user_id (nisu tajni) upisuje u red.json
- token se nikad ne ispisuje
"""
import json
import os
import sys

from threads import zahtjev

GRAPH = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v26.0")
KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RED = os.path.join(KORIJEN, "red.json")


def main():
    u = os.environ.get("META_USER_TOKEN", "").strip()
    if not u:
        print("GRESKA: secret META_USER_TOKEN nije postavljen.")
        return 1
    dozvole = zahtjev("GET", f"{GRAPH}/me/permissions", {"access_token": u}).get("data", [])
    dato = sorted(d["permission"] for d in dozvole if d.get("status") == "granted")
    print("Dozvole na tokenu:", ", ".join(dato))
    treba = {"pages_show_list", "pages_manage_posts", "pages_read_engagement",
             "instagram_basic", "instagram_content_publish"}
    fali = treba - set(dato)
    if fali:
        print("GRESKA: fale dozvole:", ", ".join(sorted(fali)))
        return 1
    stranice = zahtjev("GET", f"{GRAPH}/me/accounts", {
        "fields": "id,name,access_token,instagram_business_account{id,username}",
        "limit": "100", "access_token": u}).get("data", [])
    print("Stranice na tokenu:", ", ".join(s["name"] for s in stranice))
    lor = [s for s in stranice if "lorenti" in s["name"].lower()]
    if len(lor) != 1:
        print(f"GRESKA: ocekivana tacno jedna Lorenti stranica, nadjeno {len(lor)}.")
        return 1
    s = lor[0]
    ig = s.get("instagram_business_account") or {}
    if not ig.get("id"):
        print("GRESKA: Lorenti stranica nema povezan Instagram poslovni nalog na ovom tokenu.")
        return 1
    t = s["access_token"]
    # Provjera da token stranice radi i da Instagram dozvoljava objave.
    zahtjev("GET", f"{GRAPH}/{s['id']}", {"fields": "name", "access_token": t})
    lim = zahtjev("GET", f"{GRAPH}/{ig['id']}/content_publishing_limit",
                  {"fields": "quota_usage,config", "access_token": t})
    print(f"Stranica: {s['name']} ({s['id']}), Instagram: @{ig.get('username')} ({ig['id']}), limit: {lim.get('data')}")
    with open(os.environ["NOVI_TOKEN_DATOTEKA"], "w") as f:
        f.write(t)
    with open(RED, encoding="utf-8") as f:
        red = json.load(f)
    m = red.setdefault("meta", {"ukljuceno": False})
    m["page_id"], m["ig_user_id"], m["ig_username"] = s["id"], ig["id"], ig.get("username")
    with open(RED, "w", encoding="utf-8") as f:
        json.dump(red, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Gotovo: token stranice spreman, ID-jevi upisani u red.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
