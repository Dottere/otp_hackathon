---
name: Epic / Layer Umbrella
about: High-level layer or milestone tracker broken into sub-issues
title: "[Epic] "
labels: ""
assignees: ""
---

## What is this?
<!-- Short high-level goal of this subsystem/epic and what it transforms. -->

> [!NOTE]
> **Key concepts / contracts:** <!-- e.g., `Layer1Payload` → `Layer2Payload`, PERT (`O <= M <= P`), CQR -->

## Scope & Architecture

### Core Responsibilities
- <!-- Bullet 1 -->
- <!-- Bullet 2 -->

### Out of Scope
- <!-- Explicitly name what NOT to build here to prevent scope creep -->

## Sub-Issues
- [ ] #<id> — <!-- Sub-issue 1 -->
- [ ] #<id> — <!-- Sub-issue 2 (blocked by #<id>) -->
- [ ] #<id> — <!-- Sub-issue 3 -->

## Checklist
- [ ] Finalize design & module boundaries
- [ ] Break down into disjoint sub-issues with `blocked by #...` links
- [ ] Implement and merge each sub-issue as its own PR
- [ ] Document in `docs/<layer>.md` and mirror to `Affine`

## Plan / Diagram
<!-- Optional Mermaid diagram or architecture image -->
