"""Provjera tokena: mora vratiti profil lorenti.professional."""
import sys

from threads import OCEKIVANI_PROFIL, ja, token

podaci = ja(token())
ime = podaci.get("username")
print(f"Profil: {ime}")
print(f"Threads user id: {podaci.get('id')}")
if ime != OCEKIVANI_PROFIL:
    print(f"GRESKA: token pripada profilu {ime}, a treba {OCEKIVANI_PROFIL}.")
    sys.exit(1)
print("Token je ispravan.")
