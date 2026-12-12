# Gundars — Game of Life

Konveja šūnu simulācija ar grafisko saskarni (`tkinter`) un paša izdomātiem papildinājumiem.
Vajadzīga tikai Python standarta bibliotēka, tāpēc `requirements.txt` nav.

## Palaišana

No repozitorija saknes:

```bash
python life/Gundars/life.py                         # programma
python -m unittest life/Gundars/test_life.py -v     # noteikumu pārbaude (15 testi)
```

Atveroties laukumā jau ir Gospera glaideru lielgabals un pulsārs. Spied **▶ Sākt** vai atstarpi.

## Simulācijas noteikumi

Katrai šūnai ir 8 kaimiņi, un visas šūnas pāriet uz nākamo paaudzi **vienlaikus**: funkcija `step` no
vecā stāvokļa uzbūvē jaunu un to neizmaina pa vidu.

- **Izdzīvošana:** dzīva šūna ar 2 vai 3 dzīviem kaimiņiem paliek dzīva.
- **Nāve:** dzīva šūna ar < 2 vai > 3 kaimiņiem mirst.
- **Dzimšana:** tukša šūna ar tieši 3 kaimiņiem atdzimst.

Dzīvās šūnas glabājas kopā `{(rinda, kolonna): spēlētājs}`. Kaimiņus skaita tikai ap dzīvajām šūnām
(`Counter`), tāpēc simulācija ir ātra arī lielā laukumā.

## Papildinājumi

| Papildinājums | Kā lietot |
|---|---|
| **Zīmēšana ar peli** | Kreisā poga zīmē (var vilkt), labā dzēš |
| **12 gatavas figūras** | Glaiders, LWSS, blinkers, krupis, bāka, pulsārs, pentadekatlons, Gospera lielgabals, R-pentamino, zīle (Acorn), Diehard, bloks. Izvēlies sarakstā: zem peles redzama figūras ēna, klikšķis to novieto, **R** pagriež par 90°, **Esc** atceļ |
| **Krāsa pēc vecuma** | Jauna šūna ir dzeltena, tad oranža, sarkana un violeta; sena šūna ir zila. Stabilās daļas un jaunā aktivitāte atšķiras uzreiz |
| **Pēdas** | Nesen mirušās šūnas 8 paaudzēs izgaist zaļā tonī, tāpēc redzams kustības ceļš (piem., glaideru trajektorija) |
| **Citi noteikumi** | 7 gatavi varianti: Konvejs, HighLife, Day & Night, Seeds, Labirints, Koraļļi, Dzīve bez nāves. Var ievadīt arī savu, piem., `B36/S125` vai veco formātu `23/3` |
| **Divi spēlētāji** | Sarkanie pret zilajiem. Jaunā šūna pieder tam spēlētājam, kuram pieder vairākums no tās dzīvajiem kaimiņiem, izdzīvojusī saglabā krāsu. **Divu spēlētāju kauja** aizpilda kreiso pusi sarkanu, labo zilu, un statistika rāda, kurš uzvar |
| **Malas** | Apļveida (tors): kas iziet pa labi, ienāk pa kreisi. Bez tā malas ir „miršanas zona” |
| **Saglabāšana / ielāde** | Standarta `.cells` teksta formāts (`O` dzīva, `.` tukša). Papildus `X` ir 2. spēlētājs, `!Rule:` noteikums. Var ielādēt arī figūras no LifeWiki |
| **Stāvokļa atpazīšana** | Programma atceras pēdējos stāvokļus un parāda „stabils”, „svārstās, periods N” vai „izmiruši” |
| **Populācijas grafiks** | Šūnu skaits pēdējās 300 paaudzēs |
| **Ātrums un nejauša aizpilde** | 1–60 paaudzes sekundē; nejauša aizpilde ar izvēlētu blīvumu |

Taustiņi: atstarpe — sākt/apturēt, **N** — viens solis, **C** — notīrīt, **R** — pagriezt figūru, **Esc** —
atcelt figūru.

## Testi

[`test_life.py`](test_life.py) pārbauda loģiku bez grafiskās saskarnes:

| Pārbaude | Kas tiek gaidīts |
|---|---|
| Vientuļa šūna | Mirst |
| Šūna ar 4 kaimiņiem | Mirst |
| Tukša šūna ar 3 kaimiņiem | Atdzimst |
| Blinkers | Pēc 1 soļa vertikāls, pēc 2 atkal horizontāls (pierāda vienlaicīgu pāreju) |
| Bloks | Nemainās |
| Pulsārs | Atkārtojas ik pēc 3 paaudzēm |
| Glaiders | Pēc 4 paaudzēm pārvietojies par (1, 1) |
| Glaiders torā | Apiet visu laukumu un atgriežas sākumā |
| Laukums bez tora | Mala darbojas kā siena |
| HighLife | Tukša šūna ar 6 kaimiņiem atdzimst |
| Divi spēlētāji | Jaunā šūna iegūst vairākuma krāsu |
| Noteikuma ievade | Parsēšana un kļūdu paziņojumi |
| Figūras | Pagriešana 4 reizes atgriež to pašu figūru |
| Faili | Saglabāšana un ielāde dod to pašu stāvokli |
