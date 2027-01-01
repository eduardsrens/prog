# Čūska, kas mācās - Valters Jansons

Čūska sāk ar tukšu Q tabulu un visu iemācās no atalgojuma (+10 ābols, -10 nāve, -0,01 solis).

**Atskaite ar grafikiem: [report/report.html](report/report.html)**

```
python live.py          # logs, kurā redzams, kā čūska mācās (ātrumā "Maks." ap 1 minūti)
python train.py         # pilnais treniņš, 20-40 minūtes, saglabā q_table.json
python report.py        # eksperimenti E1-E7 un atskaite, ap 5-10 minūtēm
```

`agent.py`, `train.py` un `live.py` vajag tikai Python ar tkinter. `report.py` vajag bibliotēkas no `requirements.txt`.

## Rezultāts

Vidēji āboli 20 spēlēs ar turnīra sēklām 42-61:

| Aģents | karte_1 | karte_2 | karte_3 | Vidēji | Mana karte |
|---|---:|---:|---:|---:|---:|
| Nejaušais | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| Bāze (E1) | 17,9 | 5,0 | 1,9 | 8,3 | 6,0 |
| **Labākais (E8)** | **76,5** | **64,7** | **56,0** | **65,7** | **46,1** |

`karte.txt` (20 x 17, pieci šķēršļi) ir mana karte. Tajā aģents nekad nav trenēts, tāpēc 46,1 rāda, cik labi
iemācītais der jaunā vietā.

## Ko čūska redz

Stāvoklis ir 7 skaitļi, visi no čūskas skatpunkta (`describe` failā `agent.py`):

- **Drošība** taisni, pa labi un pa kreisi, katra no 0 līdz 3. 0 ir nāve. Pārējiem saskaita brīvās šūnas, uz kurām
  no turienes var tikt: vai to ir vismaz tik, cik gara ir čūska, un vai var tikt klāt savai astei.
- **Ābola puse**: priekšā vai aizmugurē, pa labi vai pa kreisi.
- **Aizšķērsots**: vai taisnā līnijā uz priekšu un uz sāniem ābola virzienā kaut kas ir priekšā.

**Spoguļošana.** Ābols pa kreisi ir tā pati situācija, kas ābols pa labi, tikai spogulī. Tāpēc visu pārvērš tā, lai
ābols ir pa labi. Tabula ir gandrīz uz pusi mazāka.

Tā nav ceļa meklēšana: pazīmes neskatās, kur ir ābols aiz stūra, un nesaka, uz kuru pusi iet. To izvēlas Q tabula.

## Eksperimenti

Vidēji āboli 20 spēlēs ar sēklām 2000-2019. Tās nav ne treniņā, ne turnīrā.

| Nr. | Kas mainīts | Spēles | Stāvokļi | karte_1 | karte_2 | karte_3 | Vidēji | Mana karte |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| E1 | Bāze: basic_features, tikai karte_1 | 6000 | 255 | 21,8 | 3,9 | 3,8 | 9,8 | 9,3 |
| E2 | Bāze, treniņš 3 kartēs | 6000 | 256 | 18,3 | 11,8 | 2,5 | 10,9 | 5,8 |
| E3 | Ābols un briesmas no čūskas skatpunkta | 6000 | 64 | 25,8 | 22,9 | 18,2 | 22,3 | 11,7 |
| E4 | + drošības līmeņi 0-3 | 6000 | 437 | 41,5 | 39,1 | 21,0 | 33,9 | 37,1 |
| E5 | + vai ābola virziens ir aizšķērsots | 6000 | 777 | 49,2 | 43,8 | 44,4 | 45,8 | 47,3 |
| E6 | + spoguļošana | 6000 | 431 | 48,2 | 39,8 | 40,5 | 42,9 | 51,9 |
| E7 | E6 + atalgojums par tuvošanos ābolam | 6000 | 411 | 43,6 | 46,1 | 43,8 | 44,5 | 41,6 |
| **E8** | **E6 + 10 cikli un kontrolpunkti** | 30000 | 507 | **70,5** | **62,1** | **60,8** | **64,5** | 46,6 |

## Secinājumi

- **Kāpēc bāze kartēs ar sienām ir vāja.** Tā redz tikai vienu šūnu uz priekšu. Ja ābols ir aiz sienas, stāvoklis
  atkārtojas, un čūska riņķo. Biti par aizšķērsotu virzienu (E5) `karte_3` rezultātu dubultoja.
- **Mazas atšķirības nav pierādījums.** E5, E6 un E7 atšķiras par 1-3 āboliem, bet viens treniņš ar citu nejaušību var
  mainīt rezultātu vairāk. Tāpēc nevar teikt, ka spoguļošana kaitē vai ka tuvošanās atalgojums palīdz.
- **Q-learning beigās svārstās.** Viena un tā pati tabula 200 spēļu laikā var kļūt divreiz sliktāka (pat 62 → 24
  validācijā). Tāpēc E8 α desmit reizes paceļ līdz 0,4 un samazina līdz 0,02. Katrs cikls ir jauns mēģinājums atrast
  labāku stratēģiju, un kontrolpunkti patur labāko. Lielāko pieaugumu deva tieši tas.
- **Kas nesanāk.** Kartēs `karte_4` un `karte_5` čūska riņķo 92-99 no 100 spēlēm. Tur ābols ir aiz vairākiem stūriem,
  bet pazīmes redz tikai taisnas līnijas.

## Sēklas

Visur `seed=42`. Spēles nepārklājas: treniņš 10000+, kontrolpunktu izvēle 500-514, eksperimenti 2000-2019, nāves
iemesli 3000-3099. Turnīra sēklas 42-61 izmantotas tikai gala tabulai.
