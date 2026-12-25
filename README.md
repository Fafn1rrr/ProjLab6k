# Drukāšanas pasūtījumu izpildes plānošana

Tīmekļa lietotne drukāšanas pasūtījumu un ražošanas iekārtu pārvaldībai. Ražošanas plānotājs ievada pasūtījumus (peļņa uz vienību), iekārtas (pieejamais laiks dienā, nepārtrauktas drukāšanas laiks līdz apkopei, apkopes ilgums) un apstrādes laikus, izvēlas plānošanas periodu un pasūtījumus, un sistēma aprēķina tirāžas, kas dod maksimālo peļņu. Aprēķinā ņem vērā iekārtu apkopi.

## Funkcionalitāte

- pieteikšanās sistēmā; bez pieteikšanās lapa un API nav pieejami;
- lomas, ko pārbauda serverī: `planner` (lasa un maina datus, aprēķina plānu) un `viewer` (lasa datus un aprēķina plānu, datus mainīt nevar — serveris atbild `403`);
- pasūtījumu pievienošana un rediģēšana (nosaukums, peļņa uz vienību);
- iekārtu pievienošana un rediģēšana (pieejamais laiks dienā, laiks līdz apkopei, apkopes ilgums);
- apstrādes laiku ievade katram pasūtījuma un iekārtas pārim;
- optimālā drukāšanas plāna aprēķins izvēlētajam periodam un pasūtījumiem: tirāžas, peļņa, iekārtu noslodze, apkopju skaits;
- ievades pārbaude serverī pirms aprēķina (`400` ar paziņojumu);
- datu glabāšana PostgreSQL datubāzē.

Optimizācijas modelis (veselo skaitļu lineārā programmēšana, PuLP + CBC) ir aprakstīts [modeļa dokumentācijā](docs/OptimizationModel.md), REST API — [API līgumā](docs/API_CONTRACT.md).

## Tehnoloģijas

- **Servera puse:** Python, Flask (REST API un sesijas), Psycopg, PostgreSQL, Gunicorn, PuLP ar CBC risinātāju.
- **Klienta puse:** HTML5, CSS3, JavaScript (`fetch()`), Bootstrap.
- **Vide:** Docker, Docker Compose.

## Projekta struktūra

```text
ProjLab6k/
├── backend/
│   ├── app.py                    # Flask lietotne un REST API
│   ├── auth.py                   # pieteikšanās, sesijas, lomu pārbaude, seed-users komanda
│   ├── db.py                     # savienojums ar PostgreSQL
│   ├── optimizer.py              # optimizācijas modelis (PuLP)
│   ├── optimization_service.py   # datu sagatavošana modelim un rezultāta formatēšana
│   ├── requirements.txt
│   ├── database/
│   │   ├── schema.sql            # tabulas: orders, machines, processing_times, users
│   │   └── planhistory.sql       # plānu vēstures tabulas
│   └── tests/                    # pytest testi
├── frontend/
│   ├── login.html, login.js      # pieteikšanās lapa
│   ├── planner.html, app.js      # plānotāja lietotne
│   └── style.css
├── docs/
│   ├── API_CONTRACT.md
│   └── OptimizationModel.md
├── Dockerfile
├── compose.yaml
├── .env.example                  # vides mainīgo paraugs (noslēpumi nav repozitorijā)
└── README.md
```

## Palaišana ar Docker

Nepieciešams: Git un Docker Desktop (ar Docker Compose). Python un PostgreSQL atsevišķi instalēt nav vajadzīgs.

1. Klonēt repozitoriju un atvērt mapi:

   ```bash
   git clone https://github.com/Fafn1rrr/ProjLab6k.git
   cd ProjLab6k
   ```

2. Izveidot `.env` no parauga un aizpildīt vērtības:

   ```bash
   cp .env.example .env
   ```

   | Mainīgais | Nozīme |
   |---|---|
   | `POSTGRES_PASSWORD` | datubāzes parole (tikai burti un cipari) |
   | `SECRET_KEY` | sesiju paraksta atslēga: `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `PLANNER_USERNAME`, `PLANNER_PASSWORD` | lietotājs ar lomu `planner` (parole vismaz 8 rakstzīmes) |
   | `VIEWER_USERNAME`, `VIEWER_PASSWORD` | lietotājs ar lomu `viewer` |

   `.env` nav repozitorijā (`.gitignore`). Bez `POSTGRES_PASSWORD` un `SECRET_KEY` Docker Compose nestartē.

3. Palaist:

   ```bash
   docker compose up --build
   ```

   Datubāzes tabulas tiek izveidotas pirmajā palaišanā, lietotāji no `.env` — katrā konteinera startā (`flask --app app seed-users`; paroles maiņa `.env` stājas spēkā pēc restarta).

4. Atvērt pārlūkā <http://127.0.0.1:5002> un pieteikties ar `.env` norādīto lietotāju.

Darbības pārbaude bez pieteikšanās: <http://127.0.0.1:5002/api/health> atgriež `{"status": "ok"}`.

### Svarīgi: datubāzes sējums no vecākas versijas

Init skripti (`schema.sql`, `planhistory.sql`) izpildās **tikai tad, ja datubāzes sējums ir tukšs**. Ja projekts jau iepriekš ir palaists ar vecāku versiju (tabula `books`, nav tabulas `users`, cita datubāzes parole), lietotne ar veco sējumu nedarbosies. Sējumu jāizveido no jauna — **tas izdzēš visus lokālos datus**:

```bash
docker compose down -v
docker compose up --build
```

## Lietošana

1. Pieteikties (`planner`, lai varētu mainīt datus).
2. **Machines** — pievienot iekārtas: pieejamais laiks dienā, nepārtrauktas drukāšanas laiks līdz apkopei un apkopes ilgums (stundās).
3. **Orders** — pievienot pasūtījumus ar peļņu uz vienību un apstrādes laiku uz katras iekārtas (minūtēs; `0`, ja iekārta nav vajadzīga).
4. **Processing Times** — pārbaudīt vai labot apstrādes laikus tabulā.
5. **Optimization** — izvēlēties periodu un pasūtījumus, nospiest **Calculate Optimal Plan**. Rezultātā redzamas tirāžas, peļņa un iekārtu noslodze ar apkopēm.

## Testi

```bash
python -m venv .venv
.venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt pytest
python -m pytest backend/tests
```

Testi izmanto datubāzes aizstājēju, tāpēc PostgreSQL nav vajadzīgs.

## Palaišana bez Docker (izstrādei)

Vajadzīga PostgreSQL datubāze, kurā izpildīti `backend/database/schema.sql` un `planhistory.sql`. Vides mainīgie: `DATABASE_URL` (piemēram, `postgresql://lietotajs:parole@localhost:5432/projlab`), `SECRET_KEY`, `PLANNER_*`, `VIEWER_*`.

```bash
cd backend
flask --app app seed-users
flask --app app run --port 5002
```

## Apturēšana

```bash
docker compose down      # dati paliek Docker sējumā
docker compose down -v   # izdzēš arī datubāzi
```

## Ierobežojumi

- Aprēķināto plānu saglabāšana un vēstures apskate (US12) nav realizēta; tabulas tam ir sagatavotas `planhistory.sql`.
- Pasūtījumu un iekārtu dzēšana nav realizēta.
- Lietotāju lomas tiek nolasītas pieteikšanās brīdī; lomas maiņa stājas spēkā pēc atkārtotas pieteikšanās.
- Pieteikšanās mēģinājumu skaits nav ierobežots. HTTPS nav konfigurēts (lokālā palaišana); izmantojot HTTPS, iestatīt `SESSION_COOKIE_SECURE=1`.
