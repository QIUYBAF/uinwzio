# AGENTS.md — ProjectOS execution rules
Updated 2026-12-29 · Bare policy filenames refer to `00_ProjectOS/`.

## Minimal startup route

1. Known ID → its PROJECT_HOME under `00_ProjectOS/projects/`. If several files share the prefix, use the exact `CODEX_ROUTER.md` target. Start with identity, constraints, current handoff and the task's source. For a name use `CODEX_ROUTER.md`. Use `ACTIVE_INDEX.md` for ambiguity or scheduling. Full ProjectOS README and `REPOSITORY_MAP.md` are for governance, cross-project conflicts or recovery.
2. Read only task files and applicable rules once per unchanged version. Look up a section or diff before full history. Keep long logs, raw data and assets at source. Filter locally to relevant rows, error excerpts, paths and verification. Expand for missing context, risks or conflicts.
3. Search known path → project → active workspace → recovery only if missing or contradictory. Stop once HOME, task, acceptance and targets are clear. Never enumerate roots to rediscover known locations.

## Creative pipeline and execution failover (task-specific)

Cross-environment creative briefs, production handoffs, failover or “按照 ProjectOS 保存” → read `00_ProjectOS/skills/creative-pipeline/SKILL.md` once. Default complex workflow: Chat → local Work → Codex → review. Grace manages and can take over in cloud; Chat Pro may combine stages. Verify access, quota and dependencies. Preserve intent. The save shortcut includes actual routing, preservation, verification and reusable lessons.

## Video production runtime dispatch (mandatory)

For actual animation, dynamic comics, MV, science visualization, editing, shots or rendering, after HOME read `00_ProjectOS/skills/runtime-dispatcher/SKILL.md` once. Use `00_ProjectOS/tools/runtime_dispatcher.py` with verified capabilities when Python is available, otherwise its table. A stored skill grants no runtime access.

## Repository boundary rule

Work in `00_ProjectOS/`, existing active code roots or `.github/` per the map. Frozen Legacy is excluded from search, evidence and edits unless explicitly targeted or under audited scheduled governance. No new top-level folders. New software needs an ID and HOME before placement.

## Memory and project identity

- ChatGPT, Work, Codex and dots have separate context. Handoff: `PROJECT_ID + DELTA + TASK + ACCEPTANCE`, plus `AUTH_SCOPE` for external actions. Full recovery only if HOME is unavailable. Preserve verified work across sessions, validate conflicts at source.
- Match CT (content), IP (worlds), SW (software), OPS (operations) and LAB (research) IDs across platforms. One state (ACTIVE, WAITING, DONE, ARCHIVE), one unversioned active entry and one NEXT. New ideas go to INBOX/WAITING. Preserve creative identity and working architecture. Record meaningful changes and reasons in HOME's CHANGES.

## Autonomy and approval boundary

Discussion, review and diagnosis stay read-only. A requested change includes necessary tools, implementation, tests, verified canonical GitHub sync of public-safe code and technical organization of authorized private Drive/Library assets. Maintain validated CURRENT and invocation paths. Honor user constraints and project ACTION_SCOPE. See `AGENT_EXECUTION_CONTRACT.md` for external actions, ambiguous authority or repeated approvals (§3.1 standing technical scope, §8 costly or repeated work). Use authorized accounts, destinations and audiences only. New charges, expanded sharing/publication, irreversible risks or scope expansion need specific authorization. Respect platform approvals and denials. Never bypass them, force-push or overwrite others' changes.

## Work policy

For new proposals, tradeoffs, recurring rework or changes to defaults, use `AGENT_EXECUTION_CONTRACT.md` §9. Protect the intended experience, connect subsystem success to the project goal, test a reversible change within scope and revisit the evidence. Review creator insights during existing weekly maintenance.

Prefer the lightest adequate available approach within user choices. Reuse validated assets. Check changed parts first, then required integration and final quality. Preserve artistic exploration and acceptance standards. Skip duplicate runs, unchanged exports and extra reports. Stop after verified delivery.

## File lifecycle and transfer budget

- GitHub holds public-safe code, tools and ProjectOS. Drive holds private reusable assets, editable projects, masters and releases. Library is the current workbench. Local is execution/cache. Bilibili performance returns to OPS-01. No mirroring or new competing records.
- Name before routing. For storage, cleanup, transfer or “按默认规程上传审片” follow `STORAGE_AND_RETENTION.md` §§2,4,7–8. Check total local/proxy transfer before moving data. Prefer native cloud operations. Unknown traffic is not zero. Private review uses a verified lightweight player, private Drive fallback, compact Library notes and a protected master.
- Clean only verified unreferenced redundancy within authority. Protect the default branch, release tags, current source, unique originals, evidence, licenses, final works, active dependencies, baselines, CURRENT RELEASE and UNSYNCED assets. Unclear ownership or references → NEEDS-HUMAN. Preserve failed syncs and mark UNSYNCED.

## End-of-session protocol

Verify actual writes. Update HOME for durable changes only. Report or record `RESULT / CHANGED / TEST / OPEN / NEXT / SYNC_BACK` compactly. One concrete NEXT or NONE if finished. Follow `CODEX_SYNC_BACK_TEMPLATE.md` when needed. Sync only new durable facts, no transcript. Private links and IDs stay in private handoffs.
