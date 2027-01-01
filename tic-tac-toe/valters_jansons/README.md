# 5 rindā, 15 x 15, Swap2 - Valters Jansons

Noteikumi: [RULES.md](../RULES.md). `bot.py` izmanto tikai Python standarta bibliotēku.

```
python gui.py                       # spēlē pret botu, arī ar Swap2 atklātni
python ../tournament.py             # turnīrs
python -m unittest test_bot -v      # 8 pārbaudes
```

## Kā bots izvēlas gājienu

1. **Figūras no tabulas.** Kādu figūru dos akmens brīvā rūtiņā, nosaka 4 kaimiņi uz katru pusi. Visas 65536
   kombinācijas ir sarēķinātas iepriekš, tāpēc spēles laikā tā ir viena tabulas nolasīšana. Pēc gājiena
   pārrēķina tikai skartās rūtiņas (līdz 32), nevis visu laukumu.
2. **Piespiedu gājieni.** Uzvar, bloķē piecinieku, taisa atvērtu četrinieku.
3. **VCF.** Meklē virkni, kurā katrs gājiens ir četrinieks: pretiniekam ir tikai viena atbilde, līdz rodas divi
   draudi reizē. Gājienus, pēc kuriem tāda virkne ir pretiniekam, izmet.
4. **Alfa-beta** (negamax) ar iteratīvu padziļināšanu un jau redzēto pozīciju tabulu, līdz paiet 0,36 s.

## Vērtējuma svari ir iegūti no datiem

`svari.py` izspēlē partijas botam pašam pret sevi un ar loģistisko regresiju noskaidro, kuras figūras patiešām noved
pie uzvaras. Ar šiem svariem bots uzvarēja savu iepriekšējo versiju, kurā svari bija minēti, 54 no 80 partijām.
Lielākā atziņa: gājiena tiesības ir vērtas vairāk nekā divi četrinieki, tāpēc tām ir savs skaitlis `TEMPO`.

## Swap2

Ja krāsu izvēlas pretinieks, vajag atklātni, kurā abas krāsas ir vienlīdz labas. 14 atklātnēm izspēlēju 8 partijas
botam pašam pret sevi un paturēju trīs, kurās X uzvarēja 3 vai 4 reizes. Bots tās vēl nejauši pagriež. Ja krāsu
izvēlas bots, tas ar to pašu meklēšanu novērtē pozīciju.

## Rezultāts

Pa 4 partijām pret katru no 24 repozitorija botiem (2 kā pirmais, 2 kā otrais): **92 uzvaras, 4 zaudējumi**.
Zaudēja pa vienai pret `Test4`, `peteris_punins`, `kristers_kalnins` un `valters_kudins`. Lēnākais gājiens 0,37 s.
