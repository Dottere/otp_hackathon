# EstiGraph AI — Adatbázis-architektúra (`docs/database.md`)

## 1. Architektúra és PG18 + pgvector alapelvek

- **Két elkülönített PostgreSQL séma:**
  - `app`: operatív munkatáblák, becslési futások, audit és az Alembic verziótábla (`app.alembic_version`).
  - `rag`: tudásbázis, historikus korpusz (JOSSE, TAWOS, visszacsatolt tényadatok), vektor-embeddingek és checklisták.
- **Bootstrap vs. migráció szétválasztása:**
  - A `docker/postgres/init.sql` kizárólag a `vector` extensiont, valamint az `app` és `rag` sémákat hozza létre a konténer első indításakor.
  - Minden táblát, constraintet és indexet kizárólag az **Alembic** kezel.
- **Driver, típusok és indexelés:**
  - Tisztán szinkron **SQLAlchemy 2.0** + **`psycopg[binary]` (v3)** driver.
  - Minden táblán PostgreSQL 18 natív, időrendezett **`uuidv7()`** elsődleges kulcs (`UUID(as_uuid=True)`).
  - Hibrid keresés a `rag.historical_issues` táblán: **`vector(1024)`** (`BAAI/bge-m3`) HNSW cosine indexszel + **`'english'` `TSVECTOR`** generált (`STORED`) oszlop GIN indexszel.
- **Zárt feedback loop invariáns:**
  - Nincs adatbázis-trigger. A backend service réteg szinkronizálja a lezárt `app.tasks.actual_hours` rekordokat a `rag.historical_issues` táblába (`source_dataset = 'user_feedback'`), majd beállítja az `app.tasks.feedback_synced_at` időbélyeget.

---

## 2. ER-diagram

> A `rag.historical_issues` és a `rag.checklists` szándékosan laza kapcsolatú tudásbázis-táblák: nincs kereszt-sémás idegen kulcs az `app` táblák felé, így a RAG korpusz függetlenül seedelhető és újraépíthető.

```mermaid
erDiagram
    app_projects ||--o{ app_estimation_runs : "has runs"
    app_model_runs ||--o{ app_estimation_runs : "calibrated by"
    app_estimation_runs |o--o{ app_estimation_runs : "parent_run (Scope-Shock / VoI)"
    app_estimation_runs ||--o{ app_tasks : "contains tasks"

    rag_checklists {
        uuid id PK
        varchar name
        varchar version
        varchar domain
        text description
        jsonb items
        bool is_active
        timestamptz created_at
    }

    rag_historical_issues {
        uuid id PK
        varchar source_id
        varchar source_dataset
        varchar project_key
        varchar issue_type
        varchar role
        varchar title
        text description
        float actual_hours
        float story_points
        varchar split
        bool is_outlier
        vector_1024 embedding
        tsvector search_tsv
        jsonb extra_metadata
        timestamptz created_at
    }

    app_model_runs {
        uuid id PK
        varchar model_version UK
        varchar model_type
        varchar embedding_model
        float conformal_alpha
        int train_count
        int cal_count
        int test_count
        float sa
        float mae
        float mdae
        float pred25
        float picp
        float pinaw
        float winkler
        jsonb metrics_extra
        varchar artifact_path
        bool is_active
        timestamptz created_at
    }

    app_projects {
        uuid id PK
        varchar title
        text specification
        jsonb team_constraints
        timestamptz created_at
        timestamptz updated_at
    }

    app_estimation_runs {
        uuid id PK
        uuid project_id FK
        uuid parent_run_id FK
        uuid model_run_id FK
        varchar model_version
        varchar status
        text specification_snapshot
        jsonb team_constraints_snapshot
        jsonb clarifications_applied
        bigint seed_used
        int n_simulations
        bool dag_valid
        jsonb cycles_broken
        varchar checklist_applied
        text critic_summary
        jsonb triage
        jsonb effort_summary
        jsonb makespan_summary
        jsonb result_snapshot
        jsonb voi_questions
        jsonb warnings
        float effort_p50_hours
        float effort_p90_hours
        float makespan_p50_hours
        float makespan_p90_hours
        float ambiguity_overall
        text error_message
        timestamptz created_at
    }

    app_tasks {
        uuid id PK
        uuid run_id FK
        varchar task_key
        varchar title
        text description
        varchar role
        jsonb dependencies
        jsonb ambiguity_axes
        jsonb rag_analogues
        varchar risk_notes
        bool added_by_critic
        float optimistic_hours
        float most_likely_hours
        float pessimistic_hours
        float confidence_score
        bool is_cold_start
        float start_h
        float end_h
        float slack_h
        bool is_critical
        float criticality_index
        float actual_hours
        timestamptz actual_logged_at
        timestamptz feedback_synced_at
        timestamptz created_at
    }
```

---

## 3. Tábla- és index-összefoglaló

| Séma.Tábla | Szerepkör | Fő indexek és megkötések |
| --- | --- | --- |
| `app.projects` | Projekt alapadatok, nyers specifikáció és csapatkorlátok | PK (`uuidv7()`); kaszkádolt törlés a futások felé (`ON DELETE CASCADE`). |
| `app.model_runs` | Kalibrált ML/Conformal modellek verziói és hivatalos metrikái | `uq_model_runs_model_version`; **`ix_model_runs_single_active`** parciális unique index (`WHERE is_active IS TRUE`) — egyszerre legfeljebb 1 aktív modell engedélyezett. |
| `app.estimation_runs` | Egy-egy becslési futás teljes pillanatképe, Scope-Shock/VoI láncolással (`parent_run_id`) | **`ix_estimation_runs_project_created`** (`project_id, created_at`) a projekt futástörténetéhez; `ix_estimation_runs_parent_run_id` a leszármazott futásokhoz. |
| `app.tasks` | Felbontott WBS feladatok, Layer 2 PERT becslések, Layer 3 ütemezés és feedback mezők | `uq_tasks_run_id_task_key` (egyben kiszolgálja a `WHERE run_id = ...` lekérdezéseket is); **`ix_tasks_role`** (`role`); **`ix_tasks_unsynced_feedback`** parciális index (`WHERE actual_hours IS NOT NULL AND feedback_synced_at IS NULL`) a szinkronizálatlan tényadatok gyors kigyűjtéséhez. |
| `rag.historical_issues` | Historikus feladatkorpusz (JOSSE, TAWOS, `user_feedback`) hibrid kereséshez | `uq_historical_issues_source_dataset_source_id`; **`ix_historical_issues_split_dataset`** (`split, source_dataset`); **`ix_historical_issues_search_tsv`** (GIN a generált `'english'` `TSVECTOR` oszlopon); **`ix_historical_issues_embedding_hnsw`** (HNSW `vector_cosine_ops` a `vector(1024)` oszlopon). |
| `rag.checklists` | Verziózott domain-specifikus ellenőrzőlisták a Critic agent számára | `uq_checklists_name_version`. |

### `seed_used` maszkolási szabály (`BIGINT`)
A PostgreSQL `BIGINT` előjeles 64-bites egész (max. $2^{63} - 1$). A bemenet SHA-256 hashéből képzett determinisztikus seedet tárolás előtt mindig 63 bitre kell maszkolni:

```python
seed = int.from_bytes(digest[:8], "big") & ((1 << 63) - 1)
```

*(Ha a seedet `scikit-learn` / `LightGBM` `random_state` paraméternek is átadjuk, 32-bites maszk — `(1 << 31) - 1` — használandó; a `BIGINT` mindkettőt biztonságosan tárolja.)*

---

## 4. Releváns parancsok

```bash
# Adatbázis konténer indítása a projekt gyökeréből
docker compose up -d db

# Migrációk futtatása a legfrissebb verzióra (backend/ mappából)
uv run alembic upgrade head

# Séma-eltérés ellenőrzése (CI-barát: nem-nulla exit code, ha van nem migrált modellváltozás)
uv run alembic check

# Új migráció automatikus generálása
uv run alembic revision --autogenerate -m "leiro_migracio_nev"

# Utolsó migráció visszagörgetése
uv run alembic downgrade -1
```