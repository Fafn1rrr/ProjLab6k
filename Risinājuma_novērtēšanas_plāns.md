# Risinājuma novērtēšanas plāns

**Mērķis:** Novērtēt drukāšanas plāna aprēķina pareizību, veiktspēju, uzticamību un rezultātu attēlošanas atbilstību, lai pārliecinātos, ka ražošanas plānotājs izvēlētajā periodā var iegūt peļņu maksimizējošu plānu, ievērojot iekārtu darba laika un apkopes ierobežojumus.

## 1. daļa – Funkcionālo prasību novērtēšana

Lietotāju stāsti no [prasību formulējuma](prasibas.md). Katru kritēriju vērtē ar Jā/Nē. US12 ir izvēles funkcija (Could have).

### Testa dati (references gadījumi)

Plānošanas noteikumi: R1–R3 plānošanas periods: 07.12.–11.12.2026. (5 dienas). Visas kalendārās dienas ir darba dienas, abi datumi ir ieskaitīti. Iekārtas perioda sākumā ir gatavas darbam; apkopes cikls starp dienām turpinās. Apkopi veic pēc 480 min drukāšanas pirms turpmākas drukāšanas (ilgums 60 min). Atlasīti visi pasūtījumi, ja nav norādīts citādi.

| Pasūtījums | Peļņa (EUR/gab.) | Druka (min/gab.) | Griešana (min/gab.) | Šūšana (min/gab.) | Apdare (min/gab.) |
|---|---:|---:|---:|---:|---:|
| A – Ziemas pasakas | 4,50 | 2 | 0,5 | 1 (R2: 3) | 0,8 |
| B – Rīgas vēsture | 7,00 | 4 | 1 | 2,5 | 1,5 |
| C – Programmēšana Python valodā | 5,20 | 3 | 0,8 | 1,5 | 1,2 |

| Iekārta | Darba laiks R1 (min/dienā) | Darba laiks R2 (min/dienā) |
|---|---:|---:|
| Druka | 480 | 480 |
| Griešana | 240 | 240 |
| Šūšana | 360 | 400 |
| Apdare | 300 | 300 |


R3: R1 dati, bet Drukas darba laiks ir 270 min/dienā (1350 min periodā). Samazināta iekārtas jauda ierobežo tirāžu, bet nerada neizpildāmu uzdevumu.

Kopējais pieejamais laiks ir dienu skaits × darba laiks dienā. Etalona tirāžas noteiktas, neatkarīgi pārlasot visas pieļaujamās veselo skaitļu kombinācijas; katram R1–R3 ir viens optimālais atrisinājums.

| Datu kopa | Etalona tirāžas A/B/C (gab.) | Etalona peļņa (EUR) |
|---|---|---:|
| R1 | 1080 / 0 / 0 | 4860,00 |
| R2 | 369 / 3 / 470 | 4125,50 |
| R3 | 615 / 0 / 0 | 2767,50 |

**Etalona iekārtu noslodze** (drukāšana / apkope / atlikums, min):

| Iekārta | R1 | R2 | R3 |
|---|---|---|---|
| Druka | 2160 / 240 / 0 | 2160 / 240 / 0 | 1230 / 120 / 0 |
| Griešana | 540 / 60 / 600 | 563,5 / 60 / 576,5 | 307,5 / 0 / 892,5 |
| Šūšana | 1080 / 120 / 600 | 1819,5 / 180 / 0,5 | 615 / 60 / 1125 |
| Apdare | 864 / 60 / 576 | 863,7 / 60 / 576,3 | 492 / 60 / 948 |

**A1:** 07.12.2026. (1 diena); „Testa printeris” (12 h/dienā, 4 h līdz apkopei, 1 h apkope); „Testa pasūtījums” (1 EUR/gab., 1 min/gab.). Etalons: 600 gab., 600 EUR, 600 min drukāšanas, 120 min apkopes, 0 min atlikuma.

**A2:** A1 dati, bet apstrādes laiks ir 721 min/gab. Etalons: `optimal`, 0 gab., 0 EUR, 0 min drukāšanas un apkopes, 720 min atlikuma.

Katru pārbaudi sāk ar norādīto datu kopu vai tukšu testa datubāzi. API laiki ir stundās (minūtes dala ar 60); rezultātu salīdzināšanas pielaide ir 0,01 EUR un 0,01 min (saskarnē 0,01 h, ja attēlo stundas).

### 1. Datu ievade un pārvaldība

#### Lietotāja stāsts US1 (F1, Must have)

Ražošanas plānotājs vēlas pievienot drukāšanas pasūtījumus, norādot to nosaukumus, jo tie ir nepieciešami drukāšanas plāna izveidošanai.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 1.1 | Pievienojot pasūtījumu „Ziemas pasakas” (A) ar peļņu 4,50 EUR par vienību, pēc lapas pārlādes sarakstā ir viens pasūtījums ar nosaukumu „Ziemas pasakas” un peļņu 4,50 EUR par vienību. | Manuāla pārbaude tukšā testa datubāzē. |
| 1.2 | Tukšs nosaukums vai nosaukums `A` tiek noraidīts ar kļūdas paziņojumu; ieraksts netiek izveidots. | Manuāla pārbaude ar abiem nederīgajiem nosaukumiem un peļņu 4,50 EUR. |
| 1.3 | Pēc A pasūtījuma saglabāšanas atkārtota API nolasīšana atgriež nosaukumu „Ziemas pasakas” (K4). | API tests, salīdzinot ievadīto un nolasīto nosaukumu. |

#### Lietotāja stāsts US2 (F2, Must have)

Ražošanas plānotājs vēlas norādīt katra pasūtījuma peļņu par vienību, jo sistēmai ir jāspēj maksimizēt kopējo peļņu.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 2.1 | Pievienojot „Testa pasūtījums” ar peļņu 5,50 EUR, sarakstā redzama peļņa 5,50 EUR. | Manuāla pārbaude |
| 2.2 | Peļņa −1 EUR vai `abc` tiek noraidīta ar HTTP 400; ieraksts netiek izveidots. | API tests |
| 2.3 | Pēc A pasūtījuma saglabāšanas atkārtota API nolasīšana atgriež peļņu 4,50 EUR par vienību (K4). | API tests ar R1 datiem. |

#### Lietotāja stāsts US3 (F3, Must have)

Ražošanas plānotājs vēlas norādīt plānošanas perioda sākuma un beigu datumu un atlasīt pasūtījumus, jo nepieciešams aprēķināt drukāšanas plānu izvēlētajiem pasūtījumiem noteiktā laika periodā.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 3.1 | Periods 07.12.–11.12.2026. dod 5 dienas, 07.12.–07.12.2026. dod 1 dienu, 12.12.–13.12.2026. dod 2 dienas. | API tests; pārbaudīt Drukas pieejamo laiku R1: 2400, 480 un 960 min. |
| 3.2 | Apgriezts periods 11.12.–07.12.2026., nederīgs datums 31.02.2026. vai trūkstošs beigu datums tiek noraidīts ar HTTP 400. | API tests |
| 3.3 | Atlasot tikai B (R1), rezultātā ir tikai B: 540 gab. un 3780 EUR. | Manuāla pārbaude un API tests |

#### Lietotāja stāsts US4 (F4, Must have)

Ražošanas plānotājs vēlas norādīt pieejamās drukāšanas iekārtas, jo drukāšanas plānam ir jāņem vērā pieejamās iekārtas.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 4.1 | Pievienojot „Druka” (8 h/dienā, 8 h līdz apkopei, 1 h apkope), pēc pārlādes sarakstā redzama iekārta ar ievadītajiem datiem. | Manuāla pārbaude |
| 4.2 | Iekārtas nosaukums `A` tiek noraidīts ar HTTP 400; ieraksts netiek izveidots. | API tests ar pārējiem 4.1. kritērija datiem. |
| 4.3 | Pēc Drukas iekārtas saglabāšanas atkārtota API nolasīšana atgriež nosaukumu „Druka” un darba laiku 8 h/dienā (K4). | API tests ar 4.1. kritērija datiem. |

#### Lietotāja stāsts US5 (F5, Must have)

Ražošanas plānotājs vēlas norādīt katras iekārtas pieejamo darba laiku dienā, jo plānošanā jāņem vērā gan drukāšana, gan apkopes pārtraukumi.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 5.1 | Darba laiks 8 h/dienā tiek pieņemts; 0, −10 un 25 h/dienā tiek noraidītas ar HTTP 400. | API tests ar A1 iekārtu. |
| 5.2 | R1 un R2 katrai iekārtai drukāšanas un apkopes laiku summa nepārsniedz piecu dienu darba laiku. | Automātisks tests |

#### Lietotāja stāsts US6 (F6, Must have)

Ražošanas plānotājs vēlas norādīt katra pasūtījuma viena eksemplāra izgatavošanai nepieciešamo darbības laiku uz katras iekārtas, jo sistēmai ir jāņem vērā iekārtu noslodze.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 6.1 | Pasūtījumam A ievadot 2 / 0,5 / 1 / 0,8 min (R1), pēc pārlādes redzamas visas četras vērtības. | Manuāla pārbaude |
| 6.2 | A–Druka apstrādes laiku mainot no 2 uz 3 min, saglabājas viens ieraksts ar 3 min. | API tests ar R1 datiem. |
| 6.3 | A–Druka laiks −1 min tiek noraidīts ar HTTP 400; saglabātais laiks paliek 2 min. | API tests ar R1 datiem. |
| 6.4 | Pēc A–Druka apstrādes laika saglabāšanas atkārtota API nolasīšana atgriež 2 min/gab. (K4). | API tests ar R1 datiem. |

#### Lietotāja stāsts US11 (F11, Should have)

Ražošanas plānotājs vēlas rediģēt iepriekš ievadītos pasūtījumu un iekārtu datus, jo sākotnējā informācija var mainīties.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 11.1 | A1 peļņu mainot no 1 uz 2 EUR, pēc pārlādes redzama jaunā peļņa; aprēķins dod 600 gab. un 1200 EUR. | Manuāla pārbaude |
| 11.2 | A1 iekārtas darba laiku mainot no 12 uz 8 h/dienā, pēc pārlādes redzamas 8 h; aprēķins dod 420 gab. | Manuāla pārbaude |
| 11.3 | Rediģējot neesošu pasūtījumu ar ID 999999, API atgriež 404; saraksts paliek tukšs. | API tests tukšā datubāzē. |

#### Lietotāja stāsts US13 (F13, Must have)

Ražošanas plānotājs vēlas norādīt katras iekārtas nepārtrauktas drukāšanas laiku līdz obligātajai apkopei un apkopes ilgumu, jo drukāšanas plānā jāņem vērā apkopes radītie pārtraukumi.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 13.1 | A1 iekārtai ievadot 4 h līdz apkopei un 1 h apkopes ilgumu, pēc pārlādes redzamas abas vērtības. | Manuāla pārbaude |
| 13.2 | Nepārtrauktas drukāšanas laiks 0, −1 h vai `abc` un apkopes ilgums −1 h tiek noraidīti ar HTTP 400; 4 h līdz apkopei un 0 h apkope tiek pieņemti. | API tests ar A1 iekārtu. |
| 13.3 | A1 aprēķins dod 600 gab., 600 min drukāšanas, 120 min apkopes un 0 min atlikuma. | Automātisks tests |
| 13.4 | Pēc A1 iekārtas apkopes parametru saglabāšanas atkārtota API nolasīšana atgriež 4 h līdz apkopei un 1 h apkopes ilgumu (K4). | API tests ar A1 datiem. |

### 2. Drukāšanas plāna optimizācija

#### Lietotāja stāsts US7 (F7, Must have)

Ražošanas plānotājs vēlas iegūt optimālu drukāšanas plānu atlasītajiem pasūtījumiem norādītajā periodā, jo nepieciešams maksimizēt peļņu, ievērojot iekārtu pieejamo laiku un apkopes pārtraukumus.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 7.1 | R1 aprēķinam ir statuss `optimal`, tirāžas 1080 / 0 / 0 un peļņa 4860,00 EUR. | Automātisks tests |
| 7.2 | R2 aprēķinam ir statuss `optimal`, tirāžas 369 / 3 / 470 un peļņa 4125,50 EUR. | Automātisks tests |
| 7.3 | A2 aprēķins dod `optimal`, 0 gab. un 0 EUR; atlikums ir 720 min. | Automātisks tests |
| 7.4 | Tukša pasūtījumu atlase, iekārtu neesamība, trūkstošs vai vienīgais apstrādes laiks 0 tiek noraidīts ar HTTP 400 un kļūdas paziņojumu. | API un manuāla pārbaude; katru A1 datu izmaiņu testēt atsevišķi. |
| 7.5 | Visos četros kontrolgadījumos R1, R2, R3 un A1 statuss `optimal`, tirāžas, peļņa un iekārtu laiki atbilst 1. daļas etaloniem (4/4; K1). | Automātiski testi un API rezultātu salīdzināšana ar etaloniem. |
| 7.6 | Katrā E1–E8 kombinācijā API atbildes laika mediāna 10 mērījumos nepārsniedz 3,00 s (K2). | API atbildes laika mērījums, 10 palaišanas katrai kombinācijai. |
| 7.7 | Katrā E1–E8 kombinācijā visi 10 izsaukumi ir sekmīgi un atgriež vienādus optimizācijas statusus, tirāžas un peļņu; nav `5xx` atbilžu (K3). | Atkārtoti API izsaukumi ar nemainīgiem datiem un JSON rezultātu salīdzināšana. |
| 7.8 | Četros nederīgas ievades gadījumos (peļņa −1 EUR, apstrādes laiks −1 min, laiks līdz apkopei 0 h, tukša pasūtījumu atlase) API atgriež HTTP 400 ar kļūdas paziņojumu, nevis `5xx` (K5). | API testi ar A1 datiem, katru izmaiņu pārbaudot atsevišķi. |

### 3. Rezultātu attēlošana

#### Lietotāja stāsts US8 (F8, Must have)

Ražošanas plānotājs vēlas redzēt katra atlasītā pasūtījuma aprēķināto drukājamo daudzumu, jo nepieciešams zināt, kurus pasūtījumus ir izdevīgi ražot.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 8.1 | R1 rezultātā redzamas visas trīs pasūtījumu rindas ar nosaukumiem un tirāžām 1080 / 0 / 0. | Manuāla pārbaude |
| 8.2 | R1 un R2 saskarnē attēlotās tirāžas sakrīt ar API atbildi, ieskaitot nulles vērtības (K6). | Manuāls UI/API salīdzinājums (2 pārbaudes). |

#### Lietotāja stāsts US9 (F9, Must have)

Ražošanas plānotājs vēlas redzēt aprēķināto kopējo peļņu, jo nepieciešams novērtēt izveidotā drukāšanas plāna rezultātu.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 9.1 | R1 kopējā peļņa ir 4860,00 EUR un R2 – 4125,50 EUR. | Automātisks tests un manuāls saskarnes salīdzinājums ar etalonu. |
| 9.2 | R1 un R2 saskarnē attēlotā kopējā peļņa sakrīt ar API atbildi (K6). | Manuāls UI/API salīdzinājums (2 pārbaudes, pielaide 0,01 EUR). |

#### Lietotāja stāsts US10 (F10, Should have)

Ražošanas plānotājs vēlas redzēt katras iekārtas drukāšanas laiku, apkopes laiku un atlikušo pieejamo laiku, jo nepieciešams novērtēt iekārtu noslodzi.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 10.1 | R1 Drukas iekārtai redzams drukāšanas laiks 2160 min, apkopes laiks 240 min un atlikums 0 min; Griešanai attiecīgi 540, 60 un 600 min. | Manuāla pārbaude |
| 10.2 | R1 un R2 visām četrām iekārtām drukāšanas laiks atbilst tirāžu un apstrādes laiku reizinājumu summai; apkopes laiks atbilst ciklam, un kopā ar atlikumu iegūst perioda darba laiku. | Automātisks tests pēc apkopes formulas. |
| 10.3 | R1 un R2 saskarnē attēlotie iekārtu drukāšanas, apkopes un atlikušā laika dati sakrīt ar API atbildi pēc mērvienību saskaņošanas (K6). | Manuāls UI/API salīdzinājums (2 pārbaudes; visas četras iekārtas, pielaide 0,01 h vai 0,01 min atbilstoši attēlotajai mērvienībai). |

### 4. Drukāšanas plānu saglabāšana (neobligāta)

#### Lietotāja stāsts US12 (F12, Could have)

Ražošanas plānotājs vēlas saglabāt un apskatīt iepriekš aprēķinātos drukāšanas plānus, jo tos var būt nepieciešams izmantot vēlāk.

| Nr. | Akceptēšanas kritērijs | Kā pārbaudīsim |
|---|---|---|
| 12.1 | Saglabājot R1 plānu, pēc pārlādes to var atvērt ar sākotnējiem datumiem, tirāžām un peļņu 4860 EUR. | Manuāla pārbaude |
| 12.2 | Pēc R1 plāna saglabāšanas mainot A peļņu uz 5,50 EUR, iepriekšējā plāna tirāžas un peļņa 4860 EUR nemainās. | Manuāla pārbaude |

---

## 2. daļa – Kvalitātes rādītāji un eksperimenta plāns

### 2.1. Kvalitātes rādītāji

Rādītāji izvēlēti atbilstoši ISO/IEC 25010:2023 kvalitātes raksturlielumiem. Mērķa vērtības noteiktas pirms mērījumiem.

| Nr. | Rādītājs | Mērs | Mērķa vērtība | Kā mērīsim |
|---|---|---|---|---|
| K1 | Optimizācijas pareizība (funkcionālā piemērotība) | Etaloniem atbilstošo kontrolgadījumu skaits | 4/4; tirāžas precīzas, skaitlisko vērtību novirze ≤ 0,01 | Salīdzināt R1, R2, R3 un A1 API rezultātus ar etaloniem: statusu, tirāžas, peļņu un iekārtu laikus (7.5). |
| K2 | API atbildes laiks (veiktspēja) | `POST /api/optimize` atbildes laika mediāna (s) | ≤ 3,00 s katrai kombinācijai | 10 API atbildes laika mērījumi katrā E1–E8 kombinācijā (7.6). |
| K3 | Rezultātu atkārtojamība (uzticamība) | Sekmīgo izsaukumu ar vienādiem rezultātiem skaits; servera kļūdu skaits | 10/10 katrā kombinācijā; 0 `5xx` kļūdu | 10 izsaukumi ar nemainīgiem datiem katrā E1–E8 kombinācijā; salīdzināt statusu, tirāžas un peļņu (7.7). |
| K4 | Datu saglabāšanas pareizība (funkcionālā piemērotība) | Pareizi saglabāto un atkārtoti nolasīto datu veidu skaits | 5/5 | Ar API saglabāt un atkārtoti nolasīt pasūtījuma nosaukumu, peļņu, iekārtas datus (nosaukums un darba laiks dienā), apstrādes laiku un apkopes parametrus (1.3, 2.3, 4.3, 6.4, 13.4). |
| K5 | Nederīgas ievades apstrāde (uzticamība) | Korekti noraidīto nederīgo pieprasījumu skaits | 4/4; 0 `5xx` kļūdu | API negatīvie testi: peļņa −1 EUR, apstrādes laiks −1 min, laiks līdz apkopei 0 h, tukša pasūtījumu atlase (7.8). |
| K6 | Rezultātu atbilstība saskarnē (funkcionālā piemērotība) | UI un API rezultātu sakritības pārbaužu skaits | 6/6, ievērojot attēloto mērvienību precizitāti | R1 un R2 salīdzināt tirāžas, peļņu un visu iekārtu noslodzi/apkopi/atlikušo laiku (8.2, 9.2, 10.3). |


### 2.2. Eksperimenta plāns

**Mērķis:** Noskaidrot, kā ražošanas dati, plānošanas perioda ilgums un apkopes ilgums ietekmē optimālās tirāžas, peļņu un aprēķina veiktspēju.

**Ieejas mainīgie:**

- D – ražošanas datu kopa: R1, R2.
- P – plānošanas perioda ilgums: 1 diena (07.12.2026.), 5 dienas (07.12.–11.12.2026.).
- M – vienas apkopes ilgums visām iekārtām: 0, 60 min.

**Novērtēšanas mēri:**

- Q – aprēķinātās tirāžas A/B/C (gab.).
- Z – kopējā peļņa (EUR).
- C – etalonam atbilstošo plānu skaits no 10 (tirāžas, peļņa un iekārtu laiki).
- T – API atbildes laika mediāna (s, K2).
- S – sekmīgo izsaukumu skaits no 10, kuru statuss, tirāžas un peļņa sakrīt ar pirmo sekmīgo rezultātu (K3).

**Plānošanas tabula (2 × 2 × 2 = 8 kombinācijas):**

| Nr. | D | P (dienas) | M (min) | Q (gab.) | Z (EUR) | C (/10) | T (s) | S (/10) |
|---|---|---:|---:|---|---:|---:|---:|---:|
| E1 | R1 | 1 | 0 | 240 / 0 / 0 | 1080,00 | 10 | 0,047 | 10 |
| E2 | R1 | 1 | 60 | 240 / 0 / 0 | 1080,00 | 10 | 0,054 | 10 |
| E3 | R1 | 5 | 0 | 1200 / 0 / 0 | 5400,00 | 10 | 0,050 | 10 |
| E4 | R1 | 5 | 60 | 1080 / 0 / 0 | 4860,00 | 10 | 0,046 | 10 |
| E5 | R2 | 1 | 0 | 79 / 4 / 102 | 913,90 | 10 | 0,051 | 10 |
| E6 | R2 | 1 | 60 | 79 / 4 / 102 | 913,90 | 10 | 0,050 | 10 |
| E7 | R2 | 5 | 0 | 399 / 3 / 530 | 4572,50 | 10 | 0,071 | 10 |
| E8 | R2 | 5 | 60 | 369 / 3 / 470 | 4125,50 | 10 | 0,071 | 10 |

**Etaloni** (sagaidāmie rezultāti, nevis mērījumi):

| Kombinācija | Tirāžas A/B/C (gab.) | Peļņa (EUR) |
|---|---|---:|
| E1, E2 | 240 / 0 / 0 | 1080,00 |
| E3 | 1200 / 0 / 0 | 5400,00 |
| E4 (R1) | 1080 / 0 / 0 | 4860,00 |
| E5, E6 | 79 / 4 / 102 | 913,90 |
| E7 | 399 / 3 / 530 | 4572,50 |
| E8 (R2) | 369 / 3 / 470 | 4125,50 |

### 2.3. Izpildes kārtība

1. Sagatavot R1 un R2 testa datus un fiksēt datora konfigurāciju, programmatūras versijas un izpildes vidi. Visus mērījumus veikt vienā Docker Compose vidē bez paralēlas slodzes.
2. Sagatavot E1–E8 eksperimenta kombinācijas atbilstoši plānošanas tabulai, atlasot visus trīs pasūtījumus un norādot attiecīgo plānošanas periodu un apkopes ilgumu. Nepārtrauktas drukāšanas laiks visās kombinācijās ir 480 min.
3. Pirms katras kombinācijas atjaunot testa datus un veikt vienu iesildīšanas pieprasījumu.
4. Izpildīt katru kombināciju 10 reizes (kopā 80 mērījumi), reģistrējot tirāžas, kopējo peļņu, iekārtu noslodzi, atbildes statusu un API atbildes laiku. Laiku mērīt no pieprasījuma nosūtīšanas līdz pilnas atbildes saņemšanai (taimauts 30 s). Neveiksmīgus mērījumus neaizstāt.
5. Salīdzināt visu 10 aprēķinu rezultātus ar iepriekš aprēķinātajiem etaloniem un pārbaudīt iekārtu darba laika un apkopes ierobežojumu ievērošanu. Etalona iekārtu laikus aprēķināt pēc [OptimizationModel.md](docs/OptimizationModel.md) formulas, izmantojot etalona tirāžas un konkrētās kombinācijas periodu un apkopes parametrus.
6. Aprēķināt novērtēšanas mērus un aizpildīt eksperimenta rezultātu tabulu. Q un Z ierakstīt no pirmā sekmīgā aprēķina; S noteikt, salīdzinot katru sekmīgo rezultātu ar pirmo sekmīgo rezultātu (ja tāda nav, S = 0). Fiksēt `5xx` atbilžu skaitu. T aprēķināt kā 10 atbildes laiku mediānu; ja kāds izsaukums nav sekmīgs, K2 attiecīgajā kombinācijā nav izpildīts.
7. Veikt K1, K4, K5 un K6 pārbaudes atbilstoši 1. daļas kritērijiem un novērtēt K1–K6 atbilstību noteiktajām mērķa vērtībām.
8. Formulēt secinājumus Projektēšanas pārskata sadaļā „Novērtējums”.

---

## 3. daļa – Novērtēšanas rezultāti

Mērījumi veikti 25.12.2026. Docker Compose vidē (Windows 10, Intel64 Family 6 Model 142, Python 3.13 klients), zars `integration/v2`, ar pieteikšanos un lomu pārbaudi. Klients un serveris ir vienā datorā (`127.0.0.1`), tāpēc tīkla aizture mērījumos nav ietverta. Mērījumi un pārbaudes veikti ar komandas API testu skriptiem.

### 3.1. Eksperimenta rezultāti

Rezultāti ierakstīti 2.2. sadaļas plānošanas tabulā. Visās E1–E8 kombinācijās Q un Z sakrīt ar etaloniem, C = 10/10, S = 10/10, `5xx` atbilžu nav; lielākā T mediāna ir 0,071 s (E7, E8).

### 3.2. Kvalitātes rādītāji

| Nr. | Mērķa vērtība | Iegūtais rezultāts | Izpildīts |
|---|---|---|---|
| K1 | 4/4 | 4/4 (R1, R2, R3, A1: statuss, tirāžas, peļņa un iekārtu laiki sakrīt ar etaloniem) | Jā |
| K2 | ≤ 3,00 s katrā kombinācijā | maks. mediāna 0,071 s | Jā |
| K3 | 10/10 katrā kombinācijā; 0 `5xx` | 80/80; 0 `5xx` | Jā |
| K4 | 5/5 | 5/5 | Jā |
| K5 | 4/4; 0 `5xx` | 4/4 (visi HTTP 400 ar paziņojumu, dati nemainās) | Jā |
| K6 | 6/6 | [[AIZPILDĪT pēc UI/API salīdzinājuma]] | |

### 3.3. Akceptēšanas kritēriju izpilde

Pārbaudes veids: A – API tests (akceptēšanas kritēriji), C – API tests (K1, K4, K5), E – eksperiments (E1–E8), M – manuāla pārbaude saskarnē.

| US | Kritēriji un rezultāts |
|---|---|
| US1 | 1.1 [[M]] · 1.2 Jā (A) · 1.3 Jā (C) |
| US2 | 2.1 [[M]] · 2.2 Jā (A) · 2.3 Jā (C) |
| US3 | 3.1 Jā (A) · 3.2 Jā (A) · 3.3 Jā (A; saskarnes daļa [[M]]) |
| US4 | 4.1 [[M]] · 4.2 Jā (A) · 4.3 Jā (C) |
| US5 | 5.1 Jā (A) · 5.2 Jā (A) |
| US6 | 6.1 [[M]] · 6.2 Jā (A) · 6.3 Jā (A) · 6.4 Jā (C) |
| US7 | 7.1 Jā (A) · 7.2 Jā (A) · 7.3 Jā (A) · 7.4 Jā (A) · 7.5 Jā (C) · 7.6 Jā (E) · 7.7 Jā (E) · 7.8 Jā (C) |
| US8 | 8.1 [[M]] · 8.2 [[M]] |
| US9 | 9.1 Jā (A; saskarnes daļa [[M]]) · 9.2 [[M]] |
| US10 | 10.1 [[M]] · 10.2 Jā (A) · 10.3 [[M]] |
| US11 | 11.1 Jā (A, aprēķins; saskarnes daļa [[M]]) · 11.2 Jā (A, aprēķins; saskarnes daļa [[M]]) · 11.3 Jā (A) |
| US12 | 12.1 Nē · 12.2 Nē (funkcija nav realizēta; Could have) |
| US13 | 13.1 [[M]] · 13.2 Jā (A) · 13.3 Jā (A) · 13.4 Jā (C) |

Automātiskās un API pārbaudes: 30/30 Jā. [[M]] – jāaizpilda pēc manuālās pārbaudes.

**Avots:** ISO/IEC 25010:2023; RTU Projektēšanas laboratorija, 14. lekcija “Risinājuma kvalitātes novērtēšana” (2026, 23.–25. slaids).
