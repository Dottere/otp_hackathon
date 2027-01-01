---
name: Implementation Task
about: Granular implementation sub-issue targeting a single PR
title: "[Layer X] "
labels: ""
assignees: ""
---

## Overview
<!-- 1–2 sentences: what this builds and why it matters. -->

- **Layer / Area:** `layer-1` | `layer-2` | `layer-3` | `frontend` | `infra`
- **Milestone:** <!-- e.g., M2 — Layer 2 Calibration -->
- **Dependencies:** <!-- e.g., blocked by #26, blocked by #27 (or "None") -->
- **Contract (`Input → Output`):** <!-- e.g., `Layer1Payload` → `Layer2Payload`, or `N/A` -->

## Flow / Diagram *(optional — omit for small tasks)*

```mermaid
sequenceDiagram
    autonumber
    participant Caller
    participant Component
    Caller->>Component: input
    Component-->>Caller: output
```

## Implementation Notes & Invariants
- **Key modules / files:** <!-- e.g., `backend/src/otp_hackathon/services/layer2/...` -->
- **Tech / approach:** <!-- concrete libraries, endpoints, or algorithms -->
- **Mandatory invariants (`docs/invariants.md`):**
  - <!-- e.g., Strictly filter `WHERE split = 'train' AND is_outlier = FALSE` -->
  - <!-- e.g., Enforce `O = max(0.5, O)` and `M = clip(M, O, P)` before `PertEstimate` -->

## Tasks
- [ ] Core implementation
- [ ] Unit tests (deterministic / mocked for CI)
- [ ] Integration / smoke test *(if DB, Docker, or local Ollama involved)*
- [ ] Docs updated (`docs/...` and/or `Affine`, if applicable)

## Acceptance Criteria
- [ ] <!-- Concrete, verifiable behavior or output -->
- [ ] CI passes (`ruff`, `pyright`, `pytest -m "not slow"`, `alembic check` if DB changed)
- [ ] PR title follows Conventional Commits (`feat|fix|refactor|chore|test|docs|ci(scope): ...`)
