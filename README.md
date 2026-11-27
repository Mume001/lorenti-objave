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
