# Risinājuma novērtēšanas plāns
**Dokumenta statuss:** Melnraksts  
## 1. daļa - Funkcionālo prasību novērtēšana
Lietotāju stāsti ir sadalīti četrās novērtēšanas grupās. Katrai grupai ir viens īss novērtēšanas mērķis un atsevišķi akceptēšanas kritēriji katrai US.

### Testa dati (references gadījumi)

Visi laiki ir minūtēs; katrai grāmatai ir viens pasūtījums. Visām iekārtām: maksimālais nepārtrauktas drukāšanas laiks **480 min**, apkopes ilgums **60 min**.

**Apkopes noteikums** (pēc prasību piemēra): pēc katrām 480 min drukāšanas ir 60 min apkope; pēc pēdējā drukāšanas posma apkope nav vajadzīga. Prasību piemērs: 12 h pieejamas, 4 h drukāšana, 1 h apkope → 4 + 1 + 4 + 1 + 2 = 10 h drukāšanai un 2 h apkopei.

| Grāmata | Peļņa par vienību | Min. tirāža | Druka (min/gab.) | Griešana (min/gab.) | Šūšana (min/gab.) | Apdare (min/gab.) |
|---|---|---|---|---|---|---|
| Ziemas pasakas | 4,50 | 200 | 2,0 | 0,5 | 1,0 (R2: **3,0**) | 0,8 |
| Rīgas vēsture | 7,00 | 100 | 4,0 | 1,0 | 2,5 | 1,5 |
| Programmēšana Python valodā | 5,20 | 150 | 3,0 | 0,8 | 1,5 | 1,2 |

| Iekārta | Kopējais laiks R1 | R1: drukāšana / apkope / atlikums | Kopējais laiks R2 | R2: drukāšana / apkope / atlikums |
|---|---|---|---|---|
| Druka | 2400 | 2160,0 / 240 / 0,0 | 2400 | 2160,0 / 240 / 0,0 |
| Griešana | 1200 | 547,5 / 60 / 592,5 | 1200 | 557,6 / 60 / 582,4 |
| Šūšana | 1800 | 1130,0 / 120 / 550,0 | **2000** | 1820,0 / 180 / 0,0 |
| Apdare | 1500 | 854,0 / 60 / 586,0 | 1500 | 853,6 / 60 / 586,4 |

| Gadījums | Ziemas pasakas | Rīgas vēsture | Programmēšana Python valodā | Kopējā peļņa |
|---|---|---|---|---|
| **R1** (vienkāršs, šaurais posms Druka) | 655 | 100 | 150 | 4427,50 |
| **R2** (divi šaurie posmi Druka un Šūšana) | 344 | 104 | 352 | 4106,40 |

Abiem gadījumiem ir viens optimālais atrisinājums. Daudzumi ir veseli skaitļi; laiku un peļņu salīdzina ar precizitāti 0,01.

**Ko gadījumi atklāj:**

1. Ja apkope netiek ņemta vērā, R1 dod 775 / 100 / 150 (4967,50), bet R2 dod 374 / 104 / 412.
2. Ja modelis rēķina ar daļskaitļiem un noapaļo uz leju, R2 dod 345 / 100 / 356 (4103,70, nav optimāls); ja noapaļo uz tuvāko skaitli, R2 dod 345 / 100 / 357, kas pārsniedz Drukas un Šūšanas drukāšanas laiku.

**Neizpildāmības variants (R1 dati):** Druka kopējais laiks **1350 min**. Bez apkopes laika pietiktu (minimālajām tirāžām vajag 1250 min drukāšanas), bet ar apkopi drukāšanai paliek tikai 1230 min (480 + 60 + 480 + 60 + 270), tāpēc sagaidāmais statuss ir `infeasible`.

### 1. Datu ievade un pārvaldība

**Mērķis:** Novērtēt, vai lietotājs var ievadīt un pārvaldīt drukāšanas plāna aprēķinam nepieciešamos datus, tostarp iekārtu apkopes parametrus.

> Šajā grupā pārbauda datu ievadi, saglabāšanu, rediģēšanu un apkopes parametru norādīšanu.

#### US1 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas pievienot grāmatu pasūtījumus, jo tie ir nepieciešami drukāšanas plāna izveidošanai.

**Saistītā funkcionālā prasība:** F1

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 1.1 | Izvēloties grāmatu, ievadot min. tirāžu 100 un nospiežot pievienošanas pogu, pasūtījums parādās sarakstā un paliek tur pēc lapas pārlādes | Manuāla pārbaude |
| 1.2 | Pasūtījumu ar neeksistējošu grāmatu nevar saglabāt, un tiek parādīts kļūdas ziņojums | Automātisks API tests |
| 1.3 | Pēc trīs pasūtījumu pievienošanas (R1 dati) sarakstā redzami visi trīs ar pareizu grāmatas nosaukumu un min. tirāžu | Manuāla pārbaude |
| 1.4 | **[K4]** Pēc pasūtījuma saglabāšanas atkārtots `GET /api/orders` atgriež ievadīto grāmatu un minimālo tirāžu bez vērtību zuduma | API pieprasījumu salīdzināšana pirms/pēc saglabāšanas |

#### US2 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt katras grāmatas peļņu par vienību, jo sistēmai ir jāspēj maksimizēt kopējo peļņu.

**Saistītā funkcionālā prasība:** F2

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 2.1 | Grāmatu ar peļņu 5,50 var saglabāt, un sarakstā redzama vērtība 5,50 | Manuāla pārbaude |
| 2.2 | Negatīva peļņa (-1) vai teksts tiek noraidīts ar kļūdas ziņojumu, un ieraksts netiek izveidots | Automātisks API tests |
| 2.3 | **[K5]** Pieprasījums ar peļņu -1 tiek noraidīts ar `4xx` statusu; datubāzē netiek saglabāts nederīgs ieraksts | Automātisks API tests un datubāzes ierakstu pārbaude |
| 2.4 | **[K4]** Pēc grāmatas saglabāšanas atkārtota API nolasīšana atgriež to pašu peļņu par vienību (atšķirība ≤ 0,01 EUR) | Automātisks API tests |

#### US3 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt minimālo drukājamo grāmatu skaitu, jo drukāšanas plānam ir jāievēro pasūtījumu ierobežojumi.

**Saistītā funkcionālā prasība:** F3

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 3.1 | Min. tirāža pieņem tikai veselu skaitli, lielāku par 0; vērtības 0, -5 un 2,5 tiek noraidītas | Automātisks API tests |
| 3.2 | Aprēķinātajā plānā katra pasūtījuma daudzums ir vesels skaitlis un ≥ tā min. tirāža | Automātisks tests ar R1 un R2 |

#### US4 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt pieejamās drukāšanas iekārtas, jo drukāšanas plānam ir jāņem vērā pieejamās iekārtas.

**Saistītā funkcionālā prasība:** F4

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 4.1 | Pievienotā iekārta parādās sarakstā un paliek tur pēc lapas pārlādes | Manuāla pārbaude |
| 4.2 | Iekārtu ar nosaukumu, kas īsāks par 2 rakstzīmēm, nevar saglabāt, un tiek parādīts kļūdas ziņojums | Automātisks API tests |
| 4.3 | **[K4]** Pēc iekārtas saglabāšanas atkārtota API nolasīšana atgriež pareizu nosaukumu un kopējo pieejamo laiku | Automātisks API tests, salīdzinot saglabātās vērtības |

#### US5 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt katras iekārtas kopējo pieejamo laiku, jo plānošanā jāņem vērā gan drukāšana, gan apkopes pārtraukumi.

**Saistītā funkcionālā prasība:** F5

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 5.1 | Kopējais pieejamais laiks pieņem tikai skaitli, lielāku par 0; vērtības 0 un -10 tiek noraidītas | Automātisks API tests |
| 5.2 | Aprēķinātajā plānā katrai iekārtai drukāšanas laiks + apkopes laiks nepārsniedz kopējo pieejamo laiku | Automātisks tests ar R1 un R2 |

#### US6 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt katrai grāmatai nepieciešamo iekārtas darbības laiku, jo sistēmai ir jāņem vērā iekārtu noslodze.

**Saistītā funkcionālā prasība:** F6

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 6.1 | Katram grāmatas un iekārtas pārim var ievadīt apstrādes laiku, un tas paliek saglabāts pēc lapas pārlādes | Manuāla pārbaude |
| 6.2 | Atkārtota ievade tam pašam pārim atjaunina vērtību, nevis izveido dublikātu | Automātisks API tests |
| 6.3 | Negatīvs apstrādes laiks tiek noraidīts ar kļūdas ziņojumu | Automātisks API tests |
| 6.4 | **[K4]** Pēc apstrādes laika saglabāšanas atkārtota API nolasīšana atgriež to pašu vērtību (pieļaujamā starpība 0,01 min) | Automātisks API tests |

#### US11 - Should have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas rediģēt iepriekš ievadītos grāmatu un iekārtu datus, jo sākotnējā informācija var mainīties.

**Saistītā funkcionālā prasība:** F11

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 11.1 | Pēc grāmatas peļņas rediģēšanas jaunā vērtība redzama sarakstā un tiek izmantota nākamajā aprēķinā | Manuāla pārbaude |
| 11.2 | Pēc iekārtas kopējā laika rediģēšanas jaunā vērtība redzama sarakstā pēc lapas pārlādes | Manuāla pārbaude |
| 11.3 | Rediģējot neeksistējošu ierakstu, tiek atgriezta kļūda, un dati netiek mainīti | Automātisks API tests |

#### US13 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas norādīt katras iekārtas nepārtrauktas drukāšanas laiku līdz obligātajai apkopei un apkopes ilgumu, jo drukāšanas plānā jāņem vērā apkopes radītie pārtraukumi.

**Saistītā funkcionālā prasība:** F13

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 13.1 | Katrai iekārtai var ievadīt nepārtrauktas drukāšanas laiku un apkopes ilgumu, un abas vērtības paliek saglabātas pēc lapas pārlādes | Manuāla pārbaude |
| 13.2 | Nepārtrauktas drukāšanas laiks pieņem tikai skaitli, lielāku par 0; apkopes ilgums pieņem tikai skaitli, ne mazāku par 0 | Automātisks API tests |
| 13.3 | Prasību piemērs: viena iekārta ar kopējo laiku 720 min, nepārtrauktu drukāšanu 240 min un apkopi 60 min; viena grāmata (1 min/gab., peļņa 1,00, min. tirāža 1). Plānā ir 600 gab., drukāšanas laiks 600 min, apkopes laiks 120 min, atlikums 0 | Automātisks tests un manuāla pārbaude |
| 13.4 | **[K4]** Pēc apkopes parametru saglabāšanas API atgriež tās pašas vērtības: 240 min līdz apkopei un 60 min apkopes ilgumu (vai 4 h un 1 h pie API robežas) | Automātisks API tests un atkārtota nolasīšana |

### 2. Drukāšanas plāna optimizācija

**Mērķis:** Novērtēt, vai sistēma aprēķina peļņu maksimizējošu drukāšanas plānu, ievērojot pasūtījumu minimālos daudzumus, iekārtu pieejamo laiku un obligātās apkopes pārtraukumus.

> Pārbaudēs jāņem vērā, ka iekārtas kopējais pieejamais laiks ietver arī apkopes pārtraukumus.

#### US7 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas iegūt optimālu drukāšanas plānu, jo nepieciešams maksimizēt peļņu, ievērojot pasūtījumu minimālos daudzumus, iekārtu pieejamo laiku un apkopes pārtraukumus.

**Saistītā funkcionālā prasība:** F7

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 7.1 | Ar R1 datiem sistēma atgriež statusu `optimal` un daudzumus 655 / 100 / 150, kopējā peļņa 4427,50 | Automātisks tests un manuāla pārbaude |
| 7.2 | Ar R2 datiem sistēma atgriež statusu `optimal` un daudzumus 344 / 104 / 352, kopējā peļņa 4106,40 | Automātisks tests |
| 7.3 | Ja Druka kopējais laiks ir 1350 min (R1 dati), sistēma atgriež statusu `infeasible`, un saskarne rāda saprotamu paziņojumu, nevis tehnisku kļūdu | Automātisks tests un manuāla pārbaude |
| 7.4 | Ja nav pasūtījumu, iekārtu vai apstrādes laiku, saskarne rāda paziņojumu par trūkstošajiem datiem | Manuāla pārbaude |
| 7.5 | **[K1]** Visos četros kontrolgadījumos (R1, R2, R3 un A1) statuss un piemērojamās rezultāta vērtības sakrīt ar iepriekš noteikto etalonu (4/4) | Automātiski testi un API rezultātu salīdzināšana |
| 7.6 | **[K2]** Katram eksperimenta F1–F8 scenārijam `POST /api/optimize` atbildes laika mediāna 10 mērījumos nepārsniedz 3,00 s | API darbības laika mērīšana, fiksējot 10 izsaukumu mediānu katram scenārijam |
| 7.7 | **[K3]** Atkārtojot katru F1–F8 scenāriju 10 reizes, iegūti vienādi statusi, tirāžas un kopējā peļņa; nav nevienas `5xx` atbildes | Atkārtoti API izsaukumi ar nemainīgiem datiem, salīdzinot JSON rezultātus |
| 7.8 | **[K5]** Četriem nederīgu datu variantiem API atgriež atbilstošu `4xx` statusu ar saprotamu `message`, nevis `5xx` | Automātiski API negatīvie testi |

### 3. Rezultātu attēlošana

**Mērķis:** Novērtēt, vai sistēma korekti attēlo aprēķināto drukāšanas plānu, kopējo peļņu un iekārtu noslodzi, tostarp apkopes laiku.

> Šajā grupā pārbauda lietotājam parādītās aprēķina rezultātu vērtības.

#### US8 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas redzēt, kuras grāmatas un kādā daudzumā ir jādrukā, jo nepieciešams zināt, kurus pasūtījumus ir izdevīgi ražot.

**Saistītā funkcionālā prasība:** F8

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 8.1 | Pēc aprēķina tabulā katram pasūtījumam ir viena rinda ar grāmatas nosaukumu un drukājamo daudzumu (R1: 655 / 100 / 150) | Manuāla pārbaude |
| 8.2 | Tabulā redzamie daudzumi sakrīt ar API atbildi | Manuāla pārbaude, salīdzinot ar pārlūka izstrādātāja rīkiem |
| 8.3 | **[K6]** R1 un R2 gadījumā saskarnē redzamie pasūtījumu daudzumi precīzi sakrīt ar API atbildi | Manuāls UI/API salīdzinājums (2 pārbaudes) |

#### US9 - Must have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas redzēt aprēķināto kopējo peļņu, jo nepieciešams novērtēt izveidotā drukāšanas plāna rezultātu.

**Saistītā funkcionālā prasība:** F9

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 9.1 | Kopējā peļņa ir vienāda ar Σ(daudzums × peļņa par vienību) | Automātisks tests ar R1 un R2 |
| 9.2 | Ar R1 datiem saskarnē redzama kopējā peļņa 4427,50 | Manuāla pārbaude |
| 9.3 | **[K6]** R1 un R2 gadījumā saskarnē redzamā kopējā peļņa sakrīt ar API atbildi (pieļaujamā starpība 0,01) | Manuāls UI/API salīdzinājums (2 pārbaudes) |

#### US10 - Should have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas redzēt katras iekārtas drukāšanas laiku, apkopes laiku un atlikušo pieejamo laiku, jo nepieciešams novērtēt iekārtu noslodzi.

**Saistītā funkcionālā prasība:** F10

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 10.1 | Katrai iekārtai redzams drukāšanas laiks, apkopes laiks un atlikušais laiks | Manuāla pārbaude |
| 10.2 | Ar R1 datiem vērtības sakrīt ar testa datu tabulu (piemēram, Druka 2160,0 / 240 / 0,0) | Automātisks tests un manuāla pārbaude |
| 10.3 | Katrai iekārtai drukāšanas laiks + apkopes laiks + atlikums = kopējais pieejamais laiks | Automātisks tests ar R1 un R2 |
| 10.4 | **[K6]** R1 un R2 gadījumā saskarnē norādītas iekārtu noslodzes un apkopes laika mērvienības, un attēlotās vērtības sakrīt ar API atbildi pēc mērvienību saskaņošanas (pieļaujamā starpība 0,01 h, ja UI rāda stundas ar divām zīmēm aiz komata) | Manuāls UI/API salīdzinājums un mērvienību pārbaude (2 pārbaudes) |

### 4. Drukāšanas plānu saglabāšana (neobligāta)

**Mērķis:** Novērtēt, vai lietotājs var saglabāt un atkārtoti apskatīt iepriekš aprēķinātos drukāšanas plānus.

> US12 ir Could have. Šo grupu var neiekļaut gala novērtējumā, ja funkcija netiek realizēta.

#### US12 - Could have

**Lietotāja stāsts:** Ražošanas plānotājs vēlas saglabāt un apskatīt iepriekš aprēķinātos drukāšanas plānus, jo tos var būt nepieciešams izmantot vēlāk.

**Saistītā funkcionālā prasība:** F12

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 12.1 | Aprēķinātais plāns parādās saglabāto plānu sarakstā un pēc lapas pārlādes atveras ar tiem pašiem daudzumiem un peļņu | Manuāla pārbaude |
| 12.2 | Pēc grāmatas peļņas rediģēšanas iepriekš saglabātais plāns nemainās | Manuāla pārbaude |

---

## 2. daļa – Kvalitātes rādītāji un eksperimenta plāns

### 2.1. Kvalitātes rādītāji

Novērtēšanai izvēlēti projekta vajadzībām atbilstoši **ISO/IEC 25010:2023** kvalitātes raksturlielumi: funkcionālā piemērotība, veiktspēja, uzticamība un mijiedarbība ar lietotāju.

| Nr. | Rādītājs | Mērs un kā mērīsim | Mērķa vērtība |
|---|---|---|---|
| **K1** | Optimizācijas pareizība (funkcionālā piemērotība) | Salīdzināsim R1, R2, R3 un A1 API rezultātus ar zināmajām atbildēm: statusu, tirāžas, peļņu un apkopes laiku | **4/4** pareizi; tirāžas precīzas, skaitlisko vērtību novirze ≤ 0,01 |
| **K2** | API atbildes laiks (veiktspēja) | `POST /api/optimize` atbildes laika mediāna (s); katrā F1–F8 scenārijā 10 mērījumi | **≤ 3,00 s** katram scenārijam |
| **K3** | Rezultātu atkārtojamība (uzticamība) | 10 vienādi izsaukumi ar nemainīgiem datiem; salīdzināsim statusu, tirāžas un peļņu | **10/10** vienādi rezultāti katrā scenārijā; **0** servera `5xx` kļūdu |
| **K4** | Datu saglabāšanas pareizība (funkcionālā piemērotība) | Ar API saglabāsim un atkārtoti nolasīsim 5 datu veidus: peļņu, minimālo tirāžu, iekārtu datus, apstrādes laiku un apkopes parametrus | **5/5** pareizas pārbaudes |
| **K5** | Nederīgas ievades apstrāde (uzticamība) | 4 negatīvi API testi: peļņa −1, apstrādes laiks −1, darbības laiks līdz apkopei 0, nav pasūtījumu | **4/4** korekti noraidīti; nav `5xx` kļūdu |
| **K6** | Rezultātu atbilstība saskarnē (mijiedarbība ar lietotāju) | R1 un R2 gadījumā salīdzināsim UI un API tirāžas, peļņu un iekārtu noslodzi/apkopi (6 salīdzinājumi) | **6/6** pareizas pārbaudes, ievērojot attēloto mērvienību precizitāti |

**Saikne ar 1. daļu:** papildu akceptēšanas kritērijos jau izmantotas norādes **[K1]–[K6]**. Atsevišķa kolonna ar visu kritēriju numuru uzskaitījumu nav nepieciešama.

### 2.2. Eksperimenta plāns

**Mērķis:** Novērtēt, kā ražošanas dati un iekārtu apkopes parametri ietekmē optimizācijas rezultātus un API darbības laiku.

**Vide:** Docker Compose, Flask, PostgreSQL, PuLP/CBC; visi mērījumi notiks vienā un tajā pašā konfigurācijā. Katram scenārijam izmantosim atjaunotus testa datus.

**Ieejas mainīgie:**

| Mainīgais | Vērtības |
|---|---|
| **D** – ražošanas datu kopa | R1; R2 (1. daļas references dati) |
| **W** – nepārtrauktas iekārtas darbības laiks | 240; 480 min |
| **M** – apkopes ilgums | 0; 60 min |

**Novērtēšanas mēri:** optimizācijas statuss, kopējā peļņa (EUR), saražotie daudzumi (gab.), iekārtu darba/apkopes laiks (min), API atbildes laika mediāna (s) un rezultātu atkārtojamība (/10).

**Eksperimentu kombinācijas:** 2 × 2 × 2 = **8 scenāriji**. Katram scenārijam veiksim vienu iesildīšanas pieprasījumu un 10 mērījumus. Rezultātu kolonnas aizpildīsim pēc eksperimentiem.

| Nr. | D | W (min) | M (min) | Statuss | Peļņa (EUR) | Laika mediāna (s) | Atkārtojamība (/10) |
|---|---|---:|---:|---|---:|---:|---:|
| F1 | R1 | 240 | 0 | | | | |
| F2 | R1 | 240 | 60 | | | | |
| F3 | R1 | 480 | 0 | | | | |
| F4 | R1 | 480 | 60 | | | | |
| F5 | R2 | 240 | 0 | | | | |
| F6 | R2 | 240 | 60 | | | | |
| F7 | R2 | 480 | 0 | | | | |
| F8 | R2 | 480 | 60 | | | | |

**Etalonpunkti:** F4 atbilst R1 (4427,50 EUR; 655/100/150 gab.), F8 atbilst R2 (4106,40 EUR; 344/104/352 gab.). Tie ir iepriekš aprēķināti sagaidāmie rezultāti, nevis eksperimentā iegūti mērījumi.


### 2.3. Izpildes kārtība

1. Sagatavot R1/R2 testa datus un fiksēt programmatūras versiju un izpildes vidi.
2. Izpildīt F1–F8 kombinācijas, katru atkārtojot 10 reizes; pierakstīt atbildes laiku un optimizācijas rezultātus.
3. Veikt papildu K1, K4, K5 un K6 pārbaudes; salīdzināt tās ar iepriekš noteiktajiem mērķiem un 1. daļas akceptēšanas kritērijiem.
4. Aizpildīt mērījumu tabulas un pēc tam formulēt secinājumus *Projektēšanas pārskata* sadaļā **“Novērtējums”**.

**Piezīme:** šajā dokumenta versijā faktisko mērījumu rezultāti un secinājumi nav obligāti. Mērķa vērtības noteiktas pirms eksperimenta. Iekšējā aprēķinā laiki ir minūtēs; ja API atgriež stundas, salīdzināšanai tos pārveidosim vienādās mērvienībās.

**Avots:** ISO/IEC 25010:2023; RTU Projektēšanas laboratorija, 14. lekcija “Risinājuma kvalitātes novērtēšana” (2026, 23.–25. slaids).

