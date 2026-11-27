"""Zajednicke funkcije za Threads API (samo standardna Python biblioteka)."""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://graph.threads.net/v1.0"
OCEKIVANI_PROFIL = "lorenti.professional"


def token():
    t = os.environ.get("THREADS_TOKEN", "").strip()
    if not t:
        print("GRESKA: secret THREADS_TOKEN_LORENTI nije postavljen u GitHubu.")
        sys.exit(1)
    return t


def zahtjev(metoda, url, parametri=None, pokusaja=3):
    """GET ili POST prema Threads API-ju. Token se nikad ne ispisuje."""
    parametri = dict(parametri or {})
    podaci = None
    if metoda == "GET":
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(parametri)
    else:
        podaci = urllib.parse.urlencode(parametri).encode()
    for pokusaj in range(1, pokusaja + 1):
        try:
            req = urllib.request.Request(url, data=podaci, method=metoda)
            with urllib.request.urlopen(req, timeout=60) as odg:
                return json.loads(odg.read().decode())
        except urllib.error.HTTPError as e:
            tijelo = e.read().decode(errors="replace")
            # Poruka greske od Mete ne sadrzi token, ali za svaki slucaj ga brisemo.
            t = parametri.get("access_token", "")
            if t:
                tijelo = tijelo.replace(t, "***")
            if e.code >= 500 and pokusaj < pokusaja:
                time.sleep(10 * pokusaj)
                continue
            raise RuntimeError(f"Threads API {e.code}: {tijelo}") from None
        except urllib.error.URLError as e:
            if pokusaj < pokusaja:
                time.sleep(10 * pokusaj)
                continue
            raise RuntimeError(f"Mreza: {e.reason}") from None


def ja(t):
    return zahtjev("GET", f"{API}/me", {"fields": "id,username", "access_token": t})
