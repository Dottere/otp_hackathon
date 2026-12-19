# Pydantic adatmodellek

A teljes **EstiGraph AI** rendszer (`Frontend ↔ API ↔ AI WBS ↔ RAG/ML ↔ Determinisztikus Motor`) egyetlen szigorú **Pydantic v2** szerződésláncon keresztül kommunikál (`src/otp_hackathon/schemas/`).

**Közös szabályok minden modellen:**
- `extra="forbid"`: minden elgépelt vagy ismeretlen JSON-kulcs azonnali `ValidationError`-t dob (kivéve a `@computed_field` mezőket, amelyeket a DB/JSON round-trip miatt `mode="before"` validator kezel).
- `str_strip_whitespace=True`: a felesleges kezdő/záró szóközök automatikusan levágódnak validáció előtt.
- Importálás bárhonnan: `from otp_hackathon.schemas import ProjectInput, EstimationResult`

---

# Bemenet

## ProjectInput
**Mire kell?** Ez az API belépési pontja — amit a felhasználó beküld a Frontendről egy új becslés indításakor.

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `title` | `str` (1–100 karakter) | A projekt vagy feature rövid neve. |
| `specification` | `str` (10–20 000 karakter) | A felhasználó nyers szöveges leírása (pár mondattól több oldalas specifikációig). |
| `team` | `TeamConstraints` | A rendelkezésre álló csapatkapacitás és szimulációs beállítások. |
| `seed` | `int \| None` (`>= 0`, alap: `None`) | Reprodukálható random seed. Ha `None`, a backend a bemenet hash-éből számítja ki determinisztikusan. |

**Példa használat:**
```python
inp = ProjectInput(
    title="Egyszerű bejelentkezési funkció",
    specification="Webes login felület, backend auth API és E2E tesztelés.",
    team=TeamConstraints(roles={"Frontend": 1, "Backend": 1, "QA": 1}),
)
```

## TeamConstraints
**Mire kell?** Meghatározza a csapat erőforrás-korlátait az RCPSP ütemező és a korrelált Monte Carlo szimuláció számára.

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `roles` | `dict[str, StrictInt]` (min. 1 elem) | Szerepkörönkénti fejlesztői létszám (pl. `{"backend": 2, "frontend": 1}`). |
| `hours_per_day` | `float` (`0 < x <= 24`, alap: `6.0`) | Napi effektív fejlesztési óra (meetingek nélkül) — ebből számolunk naptári munkanapot. |
| `correlation_rho` | `float \| None` (`0.0 <= x < 1.0`) | Opcionális feladat-korreláció a Monte Carlóhoz (`None` esetén az `ambiguity_score`-ból számolódik; `< 1.0`, hogy a korrelációs mátrix ne legyen szinguláris). |

**Fontos validációk:**
- A szerepkörnevek automatikusan kisbetűsre és trimmeltre normalizálódnak (`" Backend "` → `"backend"`), a normalizálás utáni ütközés (`Backend` + `backend`) hibát dob.
- A `StrictInt` kizárja a `0`/negatív létszámot és a Python `True`/`False` booleaneket is.

---

# AI WBS + TRIAGE réteg

## TriageReport
**Mire kell?** Az 1. réteg első lépésének kimenete: felméri, mennyire homályos és komplex a beérkezett specifikáció, még mielőtt feladatokra bontanánk.

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `ambiguity` | `AmbiguityScores` | 5 tengelyes homályossági pontszám (`auth`, `nfr`, `integration`, `data`, `audit`, mind `0.0–1.0`) + automatikusan számolt `overall` átlag (`@computed_field`, az LLM nem számol!). |
| `complexity_tier` | `Literal[1, 2, 3]` | `1`: egyszerű feature, `2`: közepes szolgáltatás, `3`: komplex nagyvállalati modul. |
| `detected_gaps` | `list[str]` | A specifikációból hiányzó vagy nem egyértelmű pontok rövid listája. |
| `clarification_candidates` | `list[ClarificationCandidate]` | Tisztázó kérdés-jelöltek (`axis: AmbiguityAxis`, `question: str`), amelyeket később a 3. réteg `VoI Ranker`-e rangsorol. |

## RawTaskNode
**Mire kell?** Egyetlen atomi részfeladat az 1. rétegből. **Szándékosan NINCS benne óraszám** (az *anchoring bias* elkerülése miatt — az árazás a 2. réteg dolga!).

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `id` | `str` (`^[A-Za-z0-9_-]+$`, max. 32) | Egyedi feladat-azonosító (pl. `"TASK-01"`). |
| `title` | `str` (3–150 karakter) | Rövid, cselekvő cím. |
| `description` | `str` (10–2000 karakter) | Műszaki tartalom — **ezt használja a 2. réteg Hibrid RAG (`bge-m3` + `BM25`)** a hasonló Jira-jegyek kereséséhez! |
| `role` | `str` (normalizált kisbetűs) | Felelős szerepkör (`"backend"`, `"frontend"`, `"qa"` — illeszkedik a `TeamConstraints.roles`-hoz). |
| `dependencies` | `list[str]` | Előfeltétel feladatok ID-jai (automatikusan duplikációmentesítve; önhivatkozás tiltott). |
| `ambiguity_axes` | `list[AmbiguityAxis]` | Mely homályossági tengelyek érintik a feladatot (összeköti a feladatot a VoI kérdésekkel). |
| `risk_notes` | `str \| None` | Feltárt technikai/compliance kockázatok, megjegyzések. |
| `added_by_critic` | `bool` (alap: `False`) | `True`, ha a **Pre-Mortem Critic** szúrta be (UI kiemeléshez / későbbi SSE diffhez). |

## WBSModel
**Mire kell?** A teljes, még nem becsült feladatgráf burkolója. Ebből öröklődik az **`EnrichedWBSModel`** (Pre-Mortem Critic kimenete `checklist_applied` + `critic_summary` mezőkkel), a **`Layer1Payload`** pedig egybecsomagolja a `triage` + `wbs` objektumot a 2. rétegnek.

**Fontos validáció:** A `validate_task_graph_integrity` azonnal hibát dob (és retry-ra kényszeríti az LLM-et), ha:
- két feladatnak azonos az `id`-ja, vagy
- egy `dependencies` mező nem létező `task_id`-ra hivatkozik. *(A körök feloldása a 3. réteg `NetworkX` validátorának feladata.)*

---

# RAG + CALIBRATION réteg

## RagAnalogue
**Mire kell?** Egy darab, a `PostgreSQL (pgvector)` tudásbázisból visszakeresett múltbeli Jira-feladat. Egyrészt bemenet az ML feature-ökhöz, másrészt **auditálhatóságot** ad a UI-on (*„melyik valós Jira-jegyek alapján jött ki ez a becslés?”*).

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `source_id` | `str` | Historikus jegy azonosítója (pl. `"JOSSE-412"`, `"TAWOS-109"`, `"FEEDBACK-12"`). |
| `source_dataset` | `str` (alap: `"josse"`) | Forrás neve (`josse`, `tawos`, `user_feedback`). |
| `title` | `str \| None` | Rövid cím a Frontend tooltiphez / magyarázathoz. |
| `similarity` | `float` (`0.0–1.0`) | Hibrid / reranker hasonlósági pontszám. |
| `actual_hours` | `float` (`> 0.0`) | A múltbeli feladat ténylegesen naplózott munkaórája (`timespent`). |

## CalibratedTaskNode
**Mire kell?** A `RawTaskNode` leszármazottja (minden WBS-mezőt megörököl), kiegészítve a 2. réteg ML + `MAPIE` konformális kalibrációjának eredményével.

| Új mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `pert_hours` | `PertEstimate` | Kalibrált 3-pontos becslés (`optimistic`, `most_likely`, `pessimistic`, kötelezően `0 < O <= M <= P` sorrendben!) + számolt `expected_hours` és `std_dev` (`@computed_field`). |
| `rag_analogues` | `list[RagAnalogue]` | Top-k visszakeresett Jira-analógia (cold-start esetén lehet üres lista). |
| `confidence_score` | `float` (`0.0–1.0`) | Összetett bizalmi mutató (homályosság, RAG-hasonlóság és szórás alapján). |
| `is_cold_start` | `bool` (alap: `False`) | `True`, ha nem volt elég hasonló múltbeli Jira-találat (a UI ilyenkor tágabb hibahatárra figyelmeztet). |

*(A 2. réteg teljes kimenetét a **`CalibratedWBS`** (`tasks`, `model_version`, `conformal_alpha`) és a **`Layer2Payload`** (`triage`, `calibrated_wbs`, `warnings`) fogja össze a 3. réteg felé.)*

---

# FORMÁLIS MATEMATIKA réteg

## ScheduledTask
**Mire kell?** Egy feladat konkrét időbeli elhelyezése a **Gantt-diagramhoz** (a determinisztikus CPM + RCPSP ütemező kimenete).

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `task_id` | `str` | Hivatkozás a `CalibratedTaskNode.id`-ra. |
| `role` | `str` (kisbetűsre normalizált) | A feladat szerepköre (erőforrás-sáv szerinti színezéshez). |
| `start_h`, `end_h` | `float` (`0 <= start_h <= end_h`) | Ütemezett kezdés és befejezés munkaórában. |
| `slack_h` | `float` (`>= 0.0`) | Tartalékidő (kritikus úton `0.0`). |
| `is_critical` | `bool` | Rajta van-e a feladat a *Most Likely* kritikus úton? |
| `criticality_index` | `float` (`0.0–1.0`) | A 10 000 Monte Carlo futás hány százalékában volt kritikus úton (pl. `0.86` = 86%). |

## EffortSummary
**Mire kell?** Az **összes szükséges emberóra** (költségvetési/büdzsé dimenzió) eloszlása a 10 000 korrelált Monte Carlo futásból.

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `mean_hours` | `float` (`> 0`) | Átlagos összes ráfordítás (emberóra). |
| `p10_hours`, `p50_hours`, `p90_hours` | `float` (`> 0`) | 10%-os, medián és 90%-os percentilis. |
| `abs_min_hours`, `abs_max_hours` | `float` (`> 0`) | Teljes kalibrált/szimulált alsó és felső korlát. |
| `histogram` | `HistogramBins \| None` | Előre binnelt eloszlás (`bin_edges`, `counts`), hogy a Frontend 10 000 float letöltése nélkül rajzolhassa ki a grafikont. |

**Validáció:** Garantálja a monoton sorrendet: `abs_min <= p10 <= p50 <= p90 <= abs_max`.

## MakespanSummary
**Mire kell?** A párhuzamosítás és a `TeamConstraints` figyelembevételével számolt **naptári átfutási idő** (határidő / *Time-to-Market* dimenzió — élesen elkülönítve a költségtől!).

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `mean_hours`, `p10_hours`, `p50_hours`, `p90_hours` | `float` (`> 0`, `p10 <= p50 <= p90`) | Naptári átfutási órák eloszlása. |
| `working_days_p50`, `working_days_p90` | `float` (`> 0`, `p90 >= p50`) | Átváltva munkanapokra a `TeamConstraints.hours_per_day` alapján. |
| `histogram` | `HistogramBins \| None` | Opcionális előre binnelt hisztogram a Frontend grafikonhoz. |

## VoiQuestion
**Mire kell?** Érzékenységvizsgálattal (**Value of Information**) rangsorolt tisztázó kérdés: megmutatja a Product Ownernek, **melyik 1–2 nyitott kérdés megválaszolása csökkenti legjobban a kockázatot**.

| Mező | Típus / Korlát | Mire szolgál? |
| :--- | :--- | :--- |
| `priority_rank` | `int` (`>= 1`) | Fontossági sorrend (`1` = legnagyobb hatású kérdés). |
| `axis` | `AmbiguityAxis` | Melyik homályossági tengelyhez tartozik. |
| `question` | `str` (5–300 karakter) | Konkrét kérdés a felhasználónak. |
| `related_task_ids` | `list[str]` | Mely feladatok bizonytalanságát hajtja ez a tengely. |
| `spearman_correlation` | `float \| None` (`-1.0..1.0`) | Spearman rangkorreláció a végső átfutással/ráfordítással. |
| `delta_hours_saved` | `float` (`>= 0.0`) | Hány emberórával szűkülne a bizonytalansági sáv, ha ezt tisztázzák. |

## EstimationResult
**Mire kell?** A teljes rendszer **végső API válasza** és adatbázisba mentett pillanatképe (`app.estimation_runs`). Egyetlen JSON-ben tartalmaz mindent, amire a Frontendnek és a banki auditnak szüksége van.

| Mező | Típus | Mire szolgál? |
| :--- | :--- | :--- |
| `run_id`, `project_id` | `UUID` | Futtatás és projekt egyedi azonosítói. |
| `seed_used`, `n_simulations` | `int` | Pontos seed és iterációszám (`10_000`) a 100%-os megismételhetőséghez. |
| `dag_valid`, `cycles_broken` | `bool`, `list[tuple[str, str]]` | Gráf érvényessége és az esetlegesen feloldott LLM-körök transzparens listája. |
| `triage` | `TriageReport` | 5 tengelyes homályosság és `Tier 1–3`. |
| `tasks` | `list[CalibratedTaskNode]` | Az összes feladat PERT órákkal, RAG-analógiákkal és Critic-jelöléssel. |
| `schedule` | `list[ScheduledTask]` | A Gantt-ütemterv és kritikus út adatai. |
| `effort_summary`, `makespan_summary` | `EffortSummary`, `MakespanSummary` | Költség (emberóra) és határidő (naptári nap) statisztikák + hisztogramok. |
| `voi_questions`, `warnings` | `list[VoiQuestion]`, `list[str]` | Rangsorolt tisztázó kérdések és rendszer-figyelmeztetések (pl. cold-start). |
| `model_version`, `created_at` | `str`, `datetime (UTC)` | Melyik kalibrátor verzióval és mikor készült a becslés. |

**Validáció & Round-trip használat:**
- A `validate_schedule_matches_tasks` garantálja, hogy a `schedule` és a `tasks` `task_id` halmaza pontosan megegyezzen (nincs árva Gantt-sáv).
- Mentés és visszatöltés (pl. PostgreSQL `JSONB` vagy API):
  ```python
  raw_json = result.model_dump_json()
  restored = EstimationResult.model_validate_json(raw_json)
  ```