# Lorenti Professional: objave za Threads

Automatsko objavljivanje na Threads profil **lorenti.professional** preko Threads API-ja i GitHub Actions. Sve je besplatno.

## Kako radi

1. Objave čekaju u `red.json`: vrijeme (`kada`), slika iz foldera `slike/`, tekst i status.
2. Svakih 15 minuta GitHub pokrene **Objavi na Threads**. Svaka objava kojoj je došlo vrijeme ide u dva koraka: `POST /{user-id}/threads`, pa `POST /{user-id}/threads_publish`.
3. Poslije objave status se mijenja u `objavljeno`, uz link na objavu. Ništa se ne objavljuje dvaput.
4. Slika ide Threadsu preko javnog linka na ovaj repozitorij (zato je javan). Token nije u repozitoriju.

Provjere prije svake objave: tekst najviše 500 znakova, bez crtica, najviše jedna tema (#), slika mora postojati.

## Secrets (Settings > Secrets and variables > Actions)

| Ime | Šta je |
|---|---|
| `THREADS_TOKEN_LORENTI` | Long lived Threads token za lorenti.professional |
| `GH_PAT_LORENTI` | GitHub token koji smije mijenjati secrets ovog repozitorija, za sedmičnu obnovu |

## Workflows

| Ime | Kada | Šta radi |
|---|---|---|
| Objavi na Threads | svakih 15 minuta | objavljuje objave kojima je došlo vrijeme |
| Provjera tokena | ručno | provjerava da token pripada profilu lorenti.professional |
| Obnovi Threads token | ponedjeljkom u 03:17 UTC | obnavlja token (vrijedi 60 dana) i upisuje novi u secret |

## Facebook i Instagram (od 30.11.2026)

Isti red i isti workflow "Objavi" objavljuju i na Facebook i Instagram, objavu i story (skripta `skripte/meta.py`).
Objava ide na FB i IG samo ako ima polje `meta`:

```json
"meta": {"tekst": "opis sa oko 5 hashtagova", "story": "slike/story/x-story.jpg",
         "fb": "ceka", "ig": "ceka", "fb_story": "ceka", "ig_story": "ceka"}
```

- Slika objave 1080x1350 JPEG u `slike/`, story 1080x1920 JPEG u `slike/story/`, najviše 8 MB. Skripta to provjerava prije objave.
- Sve radi tek kad je `meta.ukljuceno` true i upisani `page_id` i `ig_user_id`.
- Secret `META_PAGE_TOKEN_LORENTI` pravi ručni workflow "Postavi Meta token" iz secreta `META_USER_TOKEN` (uputstvo: Meta-token-uputstvo.pdf u projektu).
