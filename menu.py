# Hlavicka s ponukou, rovnaka na uvode aj na vsetkych strankach webu
POLOZKY = (('stanice/', 'Odchody'), ('meskania/', 'Meškania'), ('vlaky/', 'Kde je vlak'), ('vyluky/', 'Výluky'), ('#telefon', 'Stiahnuť appku'))
PREPNI = "this.setAttribute('aria-expanded',this.getAttribute('aria-expanded')!='true')"


def menu(hore='', kde=''):
    """hore: cesta ku korenu webu; kde: adresa otvorenej stranky"""
    odkazy = ''.join(f'<a href="{hore}{a}"{" aria-current=" + chr(34) + ("page" if kde == a else "true") + chr(34) if kde.startswith(a) else ""}>{n}</a>' for a, n in POLOZKY)
    return (f'<header class="hlava"><a class="znacka" href="{hore or "./"}"><img src="{hore}ikona-192.png" width="34" height="34" alt="">Stihnem</a>'
            f'<button class="ponuka" aria-expanded="false" aria-controls="menu" onclick="{PREPNI}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>Menu</button>'
            f'<nav id="menu" aria-label="Hlavné menu" onclick="this.previousElementSibling.setAttribute(\'aria-expanded\',false)">{odkazy}<a class="tlacidlo male" href="{hore}#appka">Otvoriť appku</a></nav></header>')


_kod = open('navstevnost.txt', encoding='utf-8').read().strip()
# pocitanie navstev bez cookies; prazdny navstevnost.txt ho vypne
POCITADLO = f'<script data-goatcounter="https://{_kod}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>' if _kod else ''
