# Blackjack bots - Valters Jansons

Noteikumi: [RULES.md](../RULES.md). `bot.py` izmanto tikai Python standarta bibliotēku.

```
python ../tournament.py                 # turnīra logs
python -m unittest test_bot -v          # 6 pārbaudes
python plans.py                         # kā izvēlēts mērķis 1950 (ap 1 minūti)
```

## Gājieni: aprēķins, nevis tabula

1. No 208 kārtīm atņem visas redzētās (`history`) un iegūst varbūtību katrai nākamajai kārtij.
2. Izstaigā visus veidus, kā dīleris var vilkt kārtis, un iegūst varbūtības, ka viņš beigs ar 17, 18, 19, 20, 21,
   pāri 21 vai ar blackjack.
3. Katrai atļautajai darbībai aprēķina sagaidāmo peļņu (EV) likmēs un izvēlas lielāko.

`HIT` vērtībai vajag rekursiju, jo pēc jaunas kārts atkal jāizvēlas starp `HIT` un `STAND`. Jau izrēķinātās
situācijas saglabā vārdnīcā `known`, tāpēc viens lēmums aizņem dažas milisekundes (limits ir 500 ms).

Dīleris šeit nepārbauda, vai viņam ir blackjack, un tas uzvar arī dubultotu vai dalītu roku. Tāpēc pret desmitnieku
un dūzi bots dubulto un dala uzmanīgāk nekā parastajās stratēģijas tabulās.

## Likme: spēlēt uz pirmo vietu

Turnīrā uzvar tikai tas, kuram beigās ir visvairāk žetonu. Ar likmi 10 bots beigās gandrīz vienmēr paliek pie
1000 žetoniem, bet uzvarētājam parasti ir ap 1700. Tāpēc bots līdz 1950 žetoniem liek 200 un pēc tam tikai 10.

`plans.py` izrēķina iespēju būt pirmajam pēc 100 partijām, ja zināms, ar cik žetoniem uzvarēja citi:

| Mērķis | likme 10 | likme 50 | likme 100 | likme 200 |
|---|---:|---:|---:|---:|
| 1500 | 4,1 % | 11,8 % | 19,1 % | 24,5 % |
| 1700 | 4,1 % | 14,4 % | 27,2 % | 33,4 % |
| **1950** | 4,1 % | 14,8 % | 30,3 % | **37,0 %** |
| 2300 | 4,1 % | 14,1 % | 26,4 % | 34,5 % |

## Rezultāts

`python ../tournament_cli.py --turniri 40 --seed 500`, 23 boti:

| Bots | Uzvaras | Vidēji žetoni | Izstājās |
|---|---:|---:|---:|
| **Valters Jansons** | **10 no 40** | 1018 | 21 |
| Enrijs Sapunovs | 7 | 1030 | 8 |
| YOLO-17 bot | 6 | 528 | 28 |
| Petera_bots | 4 | 986 | 12 |

Bots uzvar visbiežāk, bet pusē turnīru paliek bez žetoniem. Tā ir apzināta izvēle: otrā un pēdējā vieta šeit
ir vienādi slikta. Prognoze bija 37 %, bet iznāca 25 %. Ar 40 turnīriem nejaušība ir apmēram ±7 procentpunkti,
turklāt `plans.py` neņem vērā, ka visi boti spēlē pret vienu un to pašu dīleri.
