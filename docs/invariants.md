# EstiGraph AI — Rendszer-invariánsok & Kötelező Megkötések

| Alrendszer | Kötelező szabály / Invariáns | Miért? (Mit előz meg?) |
| :--- | :--- | :--- |
| **1. Réteg (WBS)** | A Decomposer promptba dinamikusan injektáljuk a `TeamConstraints.roles` kulcsait; **óraszámot itt tilos becsülni**. | Illeszkedő szerepkörök + *anchoring bias* elkerülése. |
| **1. Réteg (Critic)** | A Critic által beszúrt taskokon `added_by_critic=True`, a `checklist_applied` és `critic_summary` pedig végigmegy egészen az `EstimationResult`-ig. | Auditálhatóság + későbbi SSE vizuális diff támogatása. |
| **2. Réteg (RAG)** | A hibrid keresés validáció/tanítás közben szigorúan `WHERE split = 'train'` sorokból dolgozik; outlier `timespent` IQR-rel szűrve. | Adatszivárgás (*data leakage*) és 500h-s hibás jegyek kizárása. |
| **2. Réteg (Cold-Start)** | Ha a legjobb találat `similarity < küszöb`, állítsuk `is_cold_start=True`-ra, tágabb sávval és explicit `warning`-gal. | Zajos, irreleváns Jira-jegyek ne rontsák el a becslést. |
| **2. Réteg (MAPIE CQR)** | `log1p(timespent)` térben tanítunk; visszatranszformálás után `O = max(0.5, O)` és `M = clip(M, O, P)` a `PertEstimate` előtt. | Kizárja a negatív órákat és a *quantile crossing* `ValidationError`-t. |
| **3. Réteg (RCPSP)** | Ha egy task `role`-ja nincs a `TeamConstraints.roles`-ban, **ne dobjon `KeyError`-t**: `capacity = 1` fallback + `warning` az `EstimationResult`-ba. | Kritikus/biztonsági Critic-feladatok ne törjék el az ütemezőt. |
| **3. Réteg (Monte Carlo)** | Ha `ProjectInput.seed is None`, determinisztikus hash-ből számítjuk (`sha256`); ha `correlation_rho is None`, `min(0.95, 0.30 + 0.35 * ambiguity.overall)`. | 100%-os reprodukálhatóság + Cholesky szingularitás elkerülése. |
| **Backtest & Feedback** | Fő metrikák: `SA`, `MAE`, `MdAE`, `Pred(25)`, `PICP`, `PINAW`, `Winkler` (`MMRE` nem döntési metrika); feedback loop backend service-ből ír a `rag`-ba (nem DB triggerrel). | Szakmailag támadhatatlan validáció + tiszta schema-szétválasztás. |
