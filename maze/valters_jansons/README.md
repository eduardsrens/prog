# Labirints - Valters Jansons

Seši algoritmi vienā labirintā: pa vienam ar PacMan vai visi reizē sacensībā. Noteikumi: [RULES.md](../RULES.md).

```
python labirints.py                       # programma
python algoritmi.py                       # tabula visām kartēm, saglabā salidzinajums.md
python -m unittest test_labirints -v      # 7 pārbaudes
```

Vajadzīgs tikai Python 3.9+ ar tkinter, tāpēc `requirements.txt` nav.

![Sacensība manā kartē](sacensiba.png)

- **Sacensībā** visi vienā kadrā apskata vienādu šūnu skaitu, tāpēc redzams, kurš meklē gudrāk.
- **Kursa biedru kartes** programma atrod pati visās `maze/` apakšmapēs. Vienādas kartes salīdzina pēc satura un rāda
  vienreiz. Saprot arī citus apzīmējumus (`X . S E`).
- **Laiku** mēra bez animācijas: 5 mērījumu mediāna.
- Var izveidot jaunu labirintu un saglabāt to kopīgajā formātā.

## Mana karte: `karte_valters.txt`

Vidū ir atklāta zāle ar burtiem, un mērķis ir zālē, nevis stūrī. Tāpēc algoritmi uzvedas ļoti atšķirīgi:

| Algoritms | Soļi | Apskatītas šūnas | Laiks, ms |
|---|---:|---:|---:|
| BFS | 109 | 710 | 0,46 |
| DFS | 421 | 591 | 0,45 |
| A* | 109 | 157 | 0,21 |
| Alkatīgā | 139 | 153 | 0,18 |
| Divpusējā BFS | 109 | 648 | 0,48 |
| Labā roka | nav atrasts | 614 | 0,20 |

- **BFS, A\* un divpusējā BFS** atrod īsāko ceļu, bet A* tam vajag 4,5 reizes mazāk šūnu.
- **Alkatīgā** skatās tikai, cik tālu ir mērķis. Tā iekrīt burtā V un noiet 30 soļus lieku.
- **Labā roka** ir cilvēka metode: turēt roku pie sienas. Mērķis nav pie ārējās sienas, tāpēc tā apiet apli un B
  neatrod nekad.

Lielajā kartē 201 x 301 A* ir lēnākais (43 ms pret 24 ms BFS), lai gan apskata mazliet mazāk šūnu. Līdz mērķim ved
tikai viens ceļš, tāpēc minējums par attālumu nepalīdz, bet prioritāšu rinda maksā laiku. Visi skaitļi:
[salidzinajums.md](salidzinajums.md).
