# Stihnem

**Najbližší vlak, ktorý ešte chytíš.**

Napíšeš, kam ideš. Appka zistí, kde si, nájde stanicu, z ktorej budeš v cieli najskôr, spočíta cestu k nej a zvýrazní prvý vlak, ktorý stihneš.

**[Otvoriť appku](https://pietert-codes.github.io/stihnem/)**

![Štyri obrazovky appky: zadanie cieľa, vlaky z Trnavy do Košíc s mapou cesty na stanicu, zväčšená mapa a vlaky s prestupom do Banskej Bystrice](obrazky/ukazka.png)

Zľava: zadáš cieľ, vidíš cestu na stanicu aj najbližšie vlaky, mapu si môžeš zväčšiť a pri prestupe poznáš čas čakania. Tmavý je prvý vlak, ktorý ešte stihneš.

![Appka na počítači: vľavo mapa cesty na stanicu, vpravo najbližšie vlaky](obrazky/pocitac.png)

## Čo vie

- Pýta sa jedinú vec: „Kam ideš?“ Čas a polohu zistí sama.
- Spojenia počíta priamo v telefóne, preto sú hneď a fungujú aj bez internetu.
- Z okolitých staníc vyberie tú, z ktorej budeš v cieli najskôr, nie iba najbližšiu.
- Posledné ciele si zapamätá a hneď pri nich ukáže najbližší vlak.
- Ukáže cestu na stanicu na mape a čas pešo, bicyklom aj autom.
- Zobrazí priame vlaky aj prestupy, čas čakania a meškanie, ak je známe. Keď vlak mešká a nestihne prípoj, nájde iný.
- Pri výluke povie, že namiesto vlaku ide náhradný autobus, a kde stojí.
- Označí spojenia, pri ktorých by si sa vracal späť.
- Na webe má [odchody a príchody](https://pietert-codes.github.io/stihnem/stanice/) každej slovenskej stanice, [polohu a meškanie](https://pietert-codes.github.io/stihnem/vlaky/) každého vlaku a [práve meškajúce vlaky](https://pietert-codes.github.io/stihnem/meskania/).
- Na webe má aj [stránky o výlukách](https://pietert-codes.github.io/stihnem/vyluky/) podľa trate: čo platí dnes, čo sa chystá a kde stojí autobus.
- Funguje na mobile aj počítači, v prehliadači aj nainštalovaná.

Hľadá iba vlaky na Slovensku a ich pokračovanie do zahraničia, bez autobusov a MHD. Internet treba na meškania, mapu a presný čas cesty na stanicu.

## Inštalácia

- **Android:** otvor appku, ťukni na „Stiahnuť appku“ a vyber inštaláciu z prehliadača alebo súbor APK (Android 8 a novší).
- **iPhone:** otvor appku v Safari, ťukni na zdieľanie a vyber „Pridať na plochu“.
- **Počítač:** stačí prehliadač. Chrome a Edge ju vedia aj nainštalovať.

## Odkiaľ sú dáta

- **Cestovný poriadok a zoznam staníc:** otvorený grafikon ŽSR, na webe sa obnovuje raz denne
- **Meškania a cesta na stanicu:** [Transitous](https://transitous.org), [zdroje dát](https://transitous.org/sources/)
- **Náhradné autobusy:** zoznam [výluk ZSSK](https://www.zssk.sk/vyluky/), na webe sa obnovuje raz denne
- **Chystané výluky:** týždenný, mesačný a ročný [plán výluk ŽSR](https://zsr.sk/sluzby-verejnosti/pre-cestujucich/plan-vyluk)
- **Mapa:** [OpenFreeMap](https://openfreemap.org), © [OpenMapTiles](https://www.openmaptiles.org/), © [OpenStreetMap](https://www.openstreetmap.org/copyright)

Časy sú informatívne. Pri dôležitej ceste si ich over na stanici alebo u dopravcu.

## Súkromie

Appka nemá účty, reklamy ani sledovanie návštevnosti. Polohu použije až po tvojom povolení a na výpočet cesty ju pošle službe Transitous. Viac je na stránke [Súkromie](https://pietert-codes.github.io/stihnem/sukromie.html).

## Pre vývojárov

Web aj Android appka vznikajú z tých istých súborov v priečinku `web`.

| Úloha | Príkaz |
|---|---|
| Zložiť web do `docs` | `python3 web.py` |
| Zostaviť Android appku | `./zostav.sh` |
| Obnoviť zoznam staníc | `python3 stanice.py cesta/zsr.zip` |
| Obnoviť cestovný poriadok pre výpočet v telefóne | `python3 poriadok.py cesta/zsr.zip` |
| Obnoviť zoznam výluk | `python3 vyluky.py` |
| Obnoviť plán výluk (treba `pdfplumber`) | `python3 plan.py` |
| Obnoviť bežnú premávku tratí | `python3 doprava.py cesta/zsr.zip` |
| Zložiť stránky o výlukách | `python3 stranky.py` |
| Zložiť stránky staníc, vlakov a meškaní | `python3 tabule.py` |
| Vygenerovať písmo mapy | `python3 pismo_mapy.py` |
| Spustiť skúšky | `python3 stranka.py out/assets`, potom `test/telefon.py`, `test/test.py`, `test/nahradne.py`, `test/web.py`, `test/stranky.py`, `test/tabule.py` |
| Porovnať spojenia so službou Transitous | `node test/porovnaj.mjs 60 7` |
| Nové obrázky do README | `python3 test/ukazka.py` |

Spojenia počíta `web/spojenia.js` z údajov `web/poriadok.js`. Odkaz `?kam=5613206&od=5613676` otvorí appku rovno s výsledkami, čísla sú kódy staníc z `web/stanice.js`.

Priečinok `docs` zverejňuje GitHub Pages cez `.github/workflows/web.yml`. Na zostavenie Android appky treba vlastný podpisový kľúč `kluc.jks` a jeho heslo v súbore `heslo.txt`. Do repozitára nepatria. Zastávky náhradných autobusov, ktoré nie sú pri stanici, majú polohu v `zastavky.json`. Výluky, ktoré v zozname ZSSK nie sú, sa píšu ručne do `vyluky_ine.json`. Trate, ktoré majú vlastnú stránku, sú v `stranky/trate.json`, adresa webu v `domena.txt`. Stránky o výlukách, staniciach a vlakoch sa skladajú pri každom zverejnení, do repozitára sa neukladajú. Živé údaje na ne dopĺňa `stranky/web/zive.js`.

## Chyby a nápady

Napíš ich do [Issues](https://github.com/PieterT-CODES/stihnem/issues). Pri zlom spojení pridaj odkiaľ, kam a kedy si hľadal.

## Licencia

Kód je pod licenciou [MIT](LICENSE). Použitý je [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt) (BSD-3), [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) (MIT) a písma [Zilla Slab](https://github.com/mozilla/zilla-slab) a [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) (SIL OFL 1.1). Dáta majú vlastné licencie podľa zdrojov.

Neoficiálna appka. Nepatrí Železniciam Slovenskej republiky ani žiadnemu dopravcovi.
