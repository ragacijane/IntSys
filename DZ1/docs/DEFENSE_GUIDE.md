# Pysh It! — Priprema za odbranu

## 1. Šta je zadatak?

Implementirati DFS, BFS i AStar u `DZ1/core/agents.py`. Agent pomera kutije na ciljeve. Svaki potez košta 1; guranje i običan korak imaju istu cenu. Kutije su međusobno nerazlikovljive. Agent ne sme vući kutije niti gurati više od jedne. Rešenje je `Path` sa svim stanjima, uključujući početno i ciljno, ili `None` ako rešenja nema.

## 2. Arhitektura

- `main.py`: izbor mape i agenta, pokretanje i validacija putanje.
- `Grid`: zidovi, ciljevi, dimenzije i pravila kretanja.
- `State`: nepromenljivi objekat sa dva cela broja, `player` i `boxes`.
- `Agent`: osnovna klasa sa imenom, statistikom i metodom `find_path`.
- `Path`: lista stanja `nodes`; cena je `len(nodes)-1`, a broj guranja je broj prelaza u kojima se promenila maska kutija.
- `AGENTS`: rečnik koji povezuje naziv agenta sa klasom; `create_agent` pravi instancu.

### Bitmaske

Polje `(r,c)` ima indeks `r*cols+c`. Na mapi sa 7 kolona polje `(2,3)` ima indeks 17, odnosno masku `1 << 17` (131072). Svaka kutija zauzima jedan bit u `boxes`; agent ima tačno jedan bit u `player`. Zidovi i ciljevi su u Grid-u jer se ne menjaju. `grid.get_positions(mask)` daje koordinate postavljenih bitova. Dva stanja su jednaka samo ako su im jednake obe maske. `@dataclass(frozen=True, slots=True)` omogućava strukturnu jednakost, hash i zabranu obične promene atributa; zato State može biti ključ rečnika i član skupa. `grid.is_goal(state)` proverava `state.boxes == grid.goals`.

`grid.get_successors(state)` vraća samo legalne naslednike redom UP, DOWN, LEFT, RIGHT. Ne treba sam pisati pravila igre.

## 3. Python koji moraš znati

| Sintaksa                           | Značenje                                     |
| ---------------------------------- | -------------------------------------------- |
| `class BFSAgent(Agent):`           | Nasleđivanje klase Agent                     |
| `def __init__(self):`              | Konstruktor instance                         |
| `super().__init__('BFS')`          | Poziv konstruktora roditelja                 |
| `self.stats`                       | Statistika konkretne instance                |
| `-> Path \| None`                  | Anotacija mogućeg povratnog tipa             |
| `[start]`                          | Lista sa jednim elementom                    |
| `{start}`                          | Skup sa jednim elementom                     |
| `set()`                            | Prazan skup (`{}` je prazan rečnik)          |
| `{start: None}`                    | Rečnik roditelja početnog stanja             |
| `(state, parent)`                  | Tuple, uređeni par                           |
| `current, came_from = stack.pop()` | Raspakivanje para                            |
| `while queue:`                     | Ponavljaj dok red nije prazan                |
| `continue`                         | Preskoči ostatak te iteracije                |
| `return None`                      | Završi metodu bez rešenja                    |
| `reversed(successors)`             | Iteriranje obrnutim redom                    |
| `len(x)`                           | Broj elemenata                               |
| `next(counter)`                    | Sledeći broj iz brojača                      |
| `min(... for goal in goals)`       | Minimum vrednosti generisanih za sve ciljeve |

## 4. Zajedničke funkcije i statistika

`build_path(parent, goal_state)` kreće od cilja, dodaje stanje u listu, prelazi na njegovog roditelja, završava na `None`, obrće listu i vraća `Path(nodes)`. Na primer roditelji C→B→A→None daju [A,B,C]. Cena je 2.

Svaki `find_path` resetuje `SearchStats(generated=1, expanded=0, max_frontier=1)`. Početno stanje se računa i kada je već cilj. Posle `get_successors` povećavamo expanded za 1 i generated za broj svih vraćenih naslednika, pre filtriranja duplikata. Ciljno stanje se ne ekspandira. `max_frontier` je maksimum veličine otvorene strukture tokom pretrage, a ne broj posećenih stanja.

## 5. BFS — pretraga po širini

- `queue = deque([start])`: FIFO red.
- `discovered = {start}`: stanja koja su već ubačena u red.
- `parent = {start: None}`: početno stanje nema roditelja.
- `queue.popleft()` uzima najstarije stanje; proverava se cilj.
- Generišu se naslednici i ažurira statistika.
- Svaki neotkriveni naslednik odmah se označi, pamti mu se roditelj i dodaje se na kraj reda.
- Ažurira se maksimalna veličina reda. Ako se red isprazni, vraća se None.

Zašto je optimalan? FIFO obrađuje stanja po neopadajućoj dubini. Svaka grana košta 1, pa prvi izvađeni cilj ima minimalnu cenu. Ako cene nisu jednake, BFS ne garantuje najmanju cenu.

## 6. DFS — konačna implementacija

```python
class DFSAgent(Agent):
    def __init__(self):
        super().__init__('DFS')

    def find_path(self, grid: Grid, start: State) -> Path | None:
        self.stats = SearchStats(generated=1, expanded=0, max_frontier=1)
        stack = [(start, None)]
        visited = set()
        parent = {}
        while stack:
            current, came_from = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            parent[current] = came_from
            if grid.is_goal(current):
                return build_path(parent, current)
            successors = grid.get_successors(current)
            self.stats.expanded += 1
            self.stats.generated += len(successors)
            for successor in reversed(successors):
                if successor not in visited:
                    stack.append((successor, current))
            self.stats.max_frontier = max(self.stats.max_frontier, len(stack))
        return None
```

Stack je LIFO: poslednji dodat element izlazi prvi. Zato naslednike dodajemo obrnutim redom. Stanje označavamo tek pri skidanju sa steka da bismo dobili redosled klasičnog rekurzivnog DFS-a. Roditelj se tada upisuje iz tuple-a. Duplikati mogu biti na steku, ali se ne ekspandiraju ponovo. `max_frontier` broji sve zapise steka. DFS nije optimalan: može pronaći veoma dugu putanju pre kratke. Na konačnom grafu sa visited skupom završava i kad rešenja nema. Iterativna verzija izbegava ograničenje dubine Python rekurzije.

Primer: 0→[1,2], 1→[2,3]. Početni stek [(0,None)]. Posle 0: [(2,0),(1,0)]. Posle 1: [(2,0),(3,1),(2,1)]. Sledeći je 2 sa roditeljem 1, zatim 3; stari zapis (2,0) se preskače. Redosled je 0,1,2,3.

## 7. AStar — konačna logika

`f = g + h`: g je dosadašnji broj poteza, h procena preostalih poteza. Heuristika je zbir najmanjih Manhattan rastojanja svake kutije do nekog cilja. Ciljevi se mogu ponavljati u tom računu. Zidovi, druge kutije i agent se ignorišu. Manhattan(a,b) = |ar-br|+|ac-bc|.

Primer: kutije (1,1),(1,3), ciljevi (1,2),(5,5). Obe kutije imaju najbliži cilj (1,2), pa h=1+1=2. Ne treba koristiti jedinstveno uparivanje ciljeva.

Heuristika je dopustiva: svaka kutija zahteva najmanje svoje minimalno rastojanje u guranjima, a svaki potez pomera najviše jednu kutiju za jedno polje. Ignorisanje prepreka ne povećava procenu. Konzistentna je: običan korak ne menja h, a jedno guranje menja samo jednu komponentu za najviše 1. Zato h(s) ≤ 1+h(s') za svaki legalan prelaz. Cilj ima h=0. A\* sa ovom heuristikom i ispravnim praćenjem cena vraća optimalno rešenje.

### Strukture i izvršavanje

- `goals = list(grid.get_positions(grid.goals))`: ciljevi se dekodiraju jednom; lista se može ponovo iterirati, za razliku od iscrpljenog generatora.
- `counter = count()`: jedinstveni redni brojevi umetanja.
- `g_score = {start: 0}`: najbolja do sada poznata cena do stanja.
- `parent = {start: None}`: prethodnik najbolje poznate putanje.
- `heap = [(h(start), sequence, 0, start)]`: Python heap je min-heap, tuple se poredi leksikografski; prvo f, zatim insertion number. Jedinstveni brojač sprečava poređenje State objekata.
- `open_entries = {start: sequence}`: važeći zapis za svako trenutno otvoreno stanje.
- `heapq.heappop(heap)` uzima najmanji zapis. Ako sequence nije jednak važećem, zapis je zastareo i preskače se bez statistike. Inače brišemo stanje iz open_entries, proveravamo cilj i generišemo naslednike.
- `new_g = g + 1`. Ako naslednik već ima jednaku ili manju cenu, ne menjamo ga. U suprotnom ažuriramo g_score i parent, računamo new_f i dodajemo novi zapis sa novim rednim brojem. Stari zapis ostaje u heap-u ali više nije važeći.
- `max_frontier` broji živa otvorena stanja, ne zastarele heap zapise.

Primer poboljšanja: X je prvo pronađen sa g=5, h=2, f=7. Kasnije se do X dolazi sa g=3, f=5. Menjaju se roditelj i cena, ubacuje novi zapis, a stari se preskače kada dođe na red. Čak i uz konzistentnu heuristiku bolje g za još otvoreno stanje može biti pronađeno. Konzistentnost znači da se ispravno ekspandirano stanje više ne mora ponovo otvarati radi boljeg g.

## 8. Rezultati koje treba znati

Podaci su iz dostavljenih izveštaja o izvršavanju, ne iz nezavisnog pokretanja.

| Mapa       | Agent | Potezi | Guranja | generated | expanded | max_frontier |
| ---------- | ----- | -----: | ------: | --------: | -------: | -----------: |
| map0       | BFS   |      3 |       2 |        22 |        8 |            4 |
| map0       | DFS   |      5 |       2 |        33 |       13 |            6 |
| map0       | AStar |      3 |       2 |        14 |        5 |            4 |
| map1       | BFS   |     10 |       5 |      3006 |      962 |          455 |
| map1       | DFS   |    212 |      23 |     29776 |     9807 |          453 |
| map1       | AStar |     10 |       5 |       484 |      152 |          123 |
| map2       | BFS   |     15 |       6 |     39494 |    12297 |         6001 |
| map2       | DFS   |   3046 |     294 |    621484 |   199247 |         6172 |
| map2       | AStar |     15 |       6 |      4452 |     1375 |          998 |
| unsolvable | BFS   |      — |       — |        17 |        7 |            2 |
| unsolvable | DFS   |      — |       — |        17 |        7 |            3 |
| unsolvable | AStar |      — |       — |        17 |        7 |            2 |

Već rešena mapa: Path([start]), cena 0, statistika (1,0,1). Nerešiva mapa: None. A\* na map2 ekspandira znatno manje stanja od BFS-a, a cena je ista. DFS redosled je prema izveštaju proveravan na 1000 pokretanja sintetičkih grafova, bez odstupanja od rekurzivnog DFS-a.

## 9. Složenost

Za konačni graf V dostupnih stanja, E legalnih prelaza: BFS i DFS O(V+E) vremena uz prosečno konstantne hash operacije i cenu generisanja prelaza posmatranu kao konstantnu. BFS prostor O(V); konkretan DFS može imati O(E) zapisa na steku zbog duplikata, a ovde je E≤4V. A\* sa konzistentnom heuristikom, heap-om i zastarelim zapisima: O((V+E) log(V+E) + E·B·G) kao pojednostavljena gornja procena uz konstantne operacije nad maskama i koordinatama, gde B označava broj kutija, G broj ciljeva. Prostor O(V+E). Stvarni prostor stanja je kombinatoran: za F prohodnih polja i B nerazlikovljivih kutija najviše C(F,B)·(F-B) stanja. Bitmaske velikih mapa nisu nužno konstantne veličine.

## 10. Moguće modifikacije na odbrani

- UCS: A\* sa h=0. Sa jediničnim cenama daje minimalnu cenu kao BFS.
- A\* samo sa heuristikom (Greedy best-first): koristi se prioritet `f=h`, bez `g` dela. Algoritam bira stanje koje trenutno izgleda najbliže cilju i ignoriše koliko je poteza već potrošeno. To može biti brže, ali ne garantuje najkraće rešenje. Ako profesor kaže „samo heuristika“, najverovatnije misli na ovu varijantu: u heap se stavlja `(h, counter, state)`, a ne `g+h`. UCS je suprotan slučaj: koristi samo `g`.
- A\* sa `h=0`: tada je `f=g`, što je Uniform Cost Search (UCS). Pošto u trenutnom zadatku svaki potez košta 1, ponaša se kao BFS i vraća optimalan broj poteza.
- Branch-and-bound: pretraga grana kroz moguće poteze, ali čuva cenu najboljeg do tada pronađenog rešenja (`best_cost`). Za kandidat se računa donja procena, na primer `g+h`. Ako je ona veća ili jednaka `best_cost`, taj ogranak se odbacuje jer ne može dati bolje rešenje. Pošto prvi pronađeni cilj ne mora biti najbolji, pretraga mora da se nastavi posle prvog cilja.
- Ako se promeni model tako da svaki potez košta 1, koristi se `step_cost = 1` i `new_g = g + 1`. To je već sada model ovog zadatka: običan korak i guranje imaju istu cenu. Ako bi različiti potezi imali različite cene, heuristika mora biti prilagođena toj ceni i ne sme da precenjuje preostali trošak.
- Greedy best-first: prioritet samo h; ne garantuje optimalnost.
- Weighted A*: f=g+w*h, w>1; gubi opštu garanciju optimalnosti.
- Drugačiji redosled naslednika: promeniti redosled u agentu, DFS i dalje dodaje obrnutim redom. Ne menjati Grid bez zahteva.
- Drugačija cena poteza: A\* mora dodavati stvarnu cenu prelaza; heuristika mora ostati dopustiva za tu cenu.
- Heuristika koja broji kutije van cilja: svaki takav objekat zahteva bar jedno guranje; slabija ili jednaka propisanoj Manhattan heuristici.
- Ograničenje dubine DFS-a: uz stanje pratiti dubinu i pažljivo obraditi ponovne dolaske sa manjom dubinom; običan globalni visited može izgubiti rešenje.
- Broj jedinstvenih stanja nije generated: za to bi se pratio poseban skup.

## 11. Pitanja za samostalnu proveru

1. Zašto je stanje kombinacija pozicije agenta i kutija, a ne samo kutija?
2. Zašto BFS stavlja stanje u discovered pri dodavanju, a naš DFS tek pri skidanju?
3. Zašto DFS obrće naslednike?
4. Zašto ne koristimo list.pop(0) za BFS? (Pomera preostale elemente, O(n); deque.popleft je O(1).)
5. Šta bi bilo bez visited/discovered/g_score? (Ciklusi, ponovljena obrada, moguće nezavršavanje.)
6. Zašto cilj proveravamo pre get_successors?
7. Zašto A\* ima insertion counter i open_entries?
8. Da li dva stanja sa istim kutijama i različitim agentom imaju isti h? (Da, ali nisu isto stanje.)
9. Zašto A\* ne sme odmah vratiti cilj pri generisanju? (Još nije potvrđeno da je najjeftiniji otvoreni kandidat.)
10. Zašto se generated povećava i kada se nijedan naslednik ne doda u frontier?
11. Kako Path.validate proverava rešenje?
12. Koja je razlika između poteza i guranja?
13. Zašto DFS može dati 3046 poteza, a BFS 15?
14. Kako bi dokazao da je Manhattan heuristika dopustiva i konzistentna?
15. Šta se dešava sa zastarelim heap zapisom?

## 12. Pokretanje i završna provera

```bash
cd DZ1
python3 main.py maps/map0.txt DFS --headless
python3 main.py maps/map1.txt BFS --headless
python3 main.py maps/map2.txt AStar --headless
python3 main.py maps/unsolvable.txt AStar --headless
python3 main.py maps/map0.txt BFS
```

### Windows 10/11 — kratko uputstvo

1. Raspakuj ZIP tako da se `main.py`, `core`, `gui`, `img` i `maps` nalaze u istom folderu. U tom folderu otvori Command Prompt: klikni na adresnu traku u File Explorer-u, ukucaj `cmd` i pritisni Enter.
2. Proveri Python:

```bat
py --version
```

Ako `py` ne postoji, instalirati Python 3 sa python.org i uključiti **Add Python to PATH**. Umesto `py` može se koristiti i `python`.

3. Instaliraj Pygame za grafički prikaz:

```bat
py -m pip install pygame==2.6.1
```

4. Pokreni prvo proveru bez GUI-ja:

```bat
py main.py maps\map0.txt DFS --headless
py main.py maps\map1.txt BFS --headless
py main.py maps\map2.txt AStar --headless
py main.py maps\unsolvable.txt AStar --headless
```

Prve tri komande treba da ispišu `Moves: ...`, a nerešiva mapa `No solution.`. Za GUI, na primer, pokreni `py main.py maps\map0.txt AStar`. Ne pokretati `main.py` dvoklikom, jer se prozor sa greškom odmah zatvori.

Za proveru ZIP-a važi: `main.py` mora biti direktno u korenu arhive, a ne u dodatnom folderu `DZ1`. Ne slati `docs`, `.venv`, `__pycache__` ili `.pyc` fajlove. `requirements.txt` nije u predajnom ZIP-u, zato se Pygame instalira komandom iznad.

SPACE pokreće/pauzira prikaz, ENTER prikazuje kraj, R vraća početak, ESC izlazi. GUI zahteva pygame. Izveštaji nisu potvrdili GUI, zvanične referentne statistike nisu dostupne. Stari sintetički verifikacioni skript očekuje prethodnu DFS verziju i nije merodavan za konačnu verziju. Ovaj vodič nije predajni fajl. PDF propisuje ZIP, ali ne precizira njegov sadržaj; kompletan čist DZ1 je preporuka. Rok prve predaje bio je 6.12.2026. u 14:00, ažuriranje već predatog rešenja do 7.12.2026. u 14:00, odbrana 7.12. popodne.

Izvori: IS_DZ1_2026.pdf (str. 1–4), PROJECT_ANALYSIS iz dostavljenog teksta, izveštaj završne verifikacije i poslednja dostavljena DFS implementacija. Teorijska objašnjenja i moguća pitanja su dopunski materijal za učenje, ne zvanična pitanja profesora.
