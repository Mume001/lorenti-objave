"""Obnova long lived tokena (vrijedi 60 dana, obnavlja se sedmicno).

Novi token se ne ispisuje. Upisuje se u datoteku koju workflow odmah
prebacuje u GitHub secret i brise.
"""
import os
import sys

from threads import OCEKIVANI_PROFIL, ja, token, zahtjev

stari = token()
odg = zahtjev(
    "GET",
    "https://graph.threads.net/refresh_access_token",
    {"grant_type": "th_refresh_token", "access_token": stari},
)
novi = odg.get("access_token", "")
if not novi:
    print("GRESKA: Threads nije vratio novi token.")
    sys.exit(1)

# Novi token mora raditi i pripadati pravom profilu prije nego zamijeni stari.
if ja(novi).get("username") != OCEKIVANI_PROFIL:
    print("GRESKA: novi token ne pripada profilu lorenti.professional.")
    sys.exit(1)

print(f"::add-mask::{novi}")
with open(os.environ["NOVI_TOKEN_DATOTEKA"], "w") as f:
    f.write(novi)
dana = int(odg.get("expires_in", 0)) // 86400
print(f"Token obnovljen, vrijedi jos oko {dana} dana.")
