# Game of Life - Valters Jansons

Konveja šūnu simulācija ar bezgalīgu laukumu. Uzdevums: [RULES.md](../RULES.md).

```
python life.py                          # programma
python -m unittest test_dzinejs -v      # 12 pārbaudes bez loga
```

Vajadzīgs tikai Python 3.9+ ar tkinter, tāpēc `requirements.txt` nav.

![Gospera lielgabals pēc 130 paaudzēm](atteli/lielgabals.png)

## Papildinājumi

| Kas | Ko dara |
|---|---|
| **Laika josla** | Atceras pēdējās 600 paaudzes. Var pavilkt atpakaļ un turpināt no jebkuras vietas |
| **Objektu atpazīšana** | Panelī redzams, kas laukumā ir: glaideri, bloki, mirgotāji un citi. Atpazīst visās fāzēs un pagriezienos |
| **Simetriska zīmēšana** | Spogulis, krusts vai kaleidoskops: viens peles vilciens uzzīmē līdz 8 kopijām |
| **Ilgdzīvotāju meklēšana** | Izmēģina 200 nejaušus 12 x 12 laukumus un parāda to, kas dzīvo visilgāk |
| **Noteikumu slēdži** | Uzklikšķini uz skaitļa, lai mainītu, ar cik kaimiņiem šūna dzimst un izdzīvo. Ir arī 7 gatavi varianti |
| **Bezgalīgs laukums** | Tuvina ar peles ritenīti, pārvieto ar labo pogu. Malu nav |
| **Krāsa pēc vecuma** | Tikko dzimusi šūna ir gaiša, veca ir zila |
| **9 gatavas figūras** | Ar priekšskatījumu zem peles, pagriešanu un spoguļošanu |
| **Faili** | Saglabā un atver RLE formātā, tāpēc der arī figūras no LifeWiki |

![Kaleidoskopa režīms](atteli/kaleidoskops.png)

## Taustiņi

| Taustiņš | Darbība |
|---|---|
| Atstarpe | sākt vai apturēt |
| N | viens solis |
| ← un → | vienu paaudzi atpakaļ vai uz priekšu |
| R, C, F | nejaušs laukums, notīrīt, centrēt |
| Q, E, Esc | pagriezt figūru, spoguļot, atcelt |

## Kā tas strādā

`dzinejs.py` ir visi noteikumi, `life.py` ir tikai logs. Tā noteikumus var pārbaudīt bez loga.

Laukumu glabā kā vārdnīcu `{(rinda, kolonna): vecums}`, kurā ir tikai dzīvās šūnas. Vienā solī katra dzīvā
šūna "piezvana" saviem 8 kaimiņiem. Pēc tam saskaita, cik zvanu katrs saņēma, un tas arī ir dzīvo kaimiņu
skaits. Jauno paaudzi veido atsevišķā vārdnīcā, tāpēc visas šūnas mainās vienlaikus.
