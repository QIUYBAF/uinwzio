# AGENTS.md — ProjectOS execution rules

**UPDATED:** 2026-12-10

This repository is used by both ChatGPT and Codex. Treat ChatGPT cloud context and Codex/local session history as separate memory domains. Never assume another session already knows the current project state.

## Minimal startup route

The default goal is **minimum sufficient context**, not maximum repository awareness.

1. If the task or handoff already gives a Project ID, go directly to its `00_ProjectOS/projects/<PROJECT_ID>_*.md` PROJECT_HOME.
2. If the Project ID is absent but the project name is clear, use `00_ProjectOS/CODEX_ROUTER.md` to map it; do not perform a repo-wide search.
3. Read `00_ProjectOS/ACTIVE_INDEX.md` only when routing is genuinely ambiguous or the task concerns status/scheduling across projects.
4. Read the full `00_ProjectOS/README.md` / `REPOSITORY_MAP.md` only for ProjectOS policy, repository governance, storage, cross-project conflicts, or recovery work.
5. After PROJECT_HOME, read only the source files, tests, assets, or task-specific docs needed for the requested change.
6. Workflows and historical/release docs are opt-in: read them only when the task actually depends on that workflow/history.
7. If this session came from ChatGPT, use the supplied DELTA / TASK / acceptance criteria; do not reconstruct the whole prior conversation.

For the detailed low-cost routing and search escalation rules, see `00_ProjectOS/CODEX_ROUTER.md`.

## Creative pipeline and execution failover (task-specific)

For cross-environment creative briefs, technical translation, production handoffs, executor failover or the user's "按照 ProjectOS 保存" shortcut, read `00_ProjectOS/skills/creative-pipeline/SKILL.md` once after routing. Default complex work: Chat → local Work (technical director) → Codex (primary executor) → review. Grace (independent dot) is both a long-running manager and a cloud fallback executor; Chat Pro can handle suitable standalone tasks. Verify actual access, quotas and dependencies; do not assume shared memory, unlimited resources, or new authorization. Preserve creative intent and use the existing handoff/SYNC_BACK contract. The save shortcut means actually route, preserve and verify necessary outputs and reusable lessons under existing policy, not mirror all three platforms. Ordinary single-environment work need not load this skill unless the shortcut or cross-environment work applies.

## Video production runtime dispatch (mandatory)

For any actual animation, dynamic comic, MV, science visualization, video editing, camera shot or rendering task, after locating PROJECT_HOME read `00_ProjectOS/skills/runtime-dispatcher/SKILL.md` once. It is the canonical Runtime Dispatcher across Chat / Work / Codex / dots. Use `00_ProjectOS/tools/runtime_dispatcher.py` when Python is available, with verified per-session capabilities; otherwise follow its table. Never infer that a stored skill grants runtime access. Pure discussion remains read-only. This is a task-specific workflow, not another global startup scan.

## Stop-search rule

Stop gathering context and begin execution once all are known:
- the unique PROJECT_HOME;
- the current TASK;
- acceptance criteria;
- the concrete files/paths to inspect or modify;
- no blocking contradiction remains.

Do not keep scanning unrelated projects merely to gain broader context.

## Repository boundary rule

Normal work is restricted to the current zones documented in `00_ProjectOS/REPOSITORY_MAP.md`.

Treat old topic/category roots such as `其他/`, `化学/`, `思想/`, `教育/`, `数学/`, `文学/`, `术数/`, `电脑/`, `templates/` and the old static-site generator files as **Frozen Legacy**.

Unless the task explicitly targets historical material:
- do not recursively search those roots;
- do not write new project assets there;
- do not use them as evidence for current project state;
- do not opportunistically mutate them during ordinary project work; the scheduled governance task may delete or consolidate them after dependency and value audit.

Do not create new top-level project/test folders. A new software project must first receive a ProjectOS ID and PROJECT_HOME; then decide deliberately whether it belongs in this repository or a separate repo.

## Memory rule

Codex thread history is execution context, not durable project memory. Durable facts must live in PROJECT_HOME, Git, or the canonical Drive location.

On later sessions prefer a small handoff: `PROJECT_ID + DELTA + TASK + acceptance criteria`. A full self-contained handoff is only needed when the canonical PROJECT_HOME is missing or inaccessible.

Before ending meaningful work, return `RESULT / CHANGED / TEST / OPEN / NEXT / SYNC_BACK`. SYNC_BACK contains only durable facts the cloud side needs to persist.

## Project IDs

- `CT-*` content/video series
- `IP-*` original IP/worldbuilding
- `SW-*` software/tools
- `OPS-*` operations/publishing
- `LAB-*` study/research

Use the same project ID in ChatGPT group names, Codex/local folders, Google Drive folders, filenames and handoffs whenever possible.

## Source-of-truth rules

- GitHub: tool/skill library and control plane — code, reusable scripts, dispatcher, ProjectOS, PROJECT_HOME, technical history.
- Google Drive: canonical material and delivery library — reusable source media, editable creative projects, masters, final packages and permitted large binaries.
- ChatGPT Library: AI workbench — compact active references, scripts/storyboards, review frames/notes, handoffs and incoming assets pending routing; not a mirrored Drive. Protect unique unsynced assets. See `00_ProjectOS/STORAGE_AND_RETENTION.md` §2.
- Local filesystem/Codex: execution workspace and cache unless committed/uploaded.
- Bilibili: publishing endpoint and performance feedback, not asset storage.

Do not create another source of truth without explicitly recording why.

## Search escalation

Use the cheapest level that can answer the task:

1. **Known path** — read/modify directly; no search.
2. **Project scope** — search only the matching project/code directory.
3. **Current workspace** — search `.github/`, `00_ProjectOS/`, and known active code roots.
4. **Repository recovery** — repo-wide search only when canonical paths are missing or contradictory.

A broad GitHub search still excludes Frozen Legacy unless the target is known to predate ProjectOS. Do not enumerate Drive/GitHub roots simply to rediscover locations already recorded in PROJECT_HOME.

## ACTIVE rule

Each project has one state: `ACTIVE`, `WAITING`, `DONE`, or `ARCHIVE`.
A current project must have only one unversioned ACTIVE entry and exactly one NEXT.
Never create parallel folders like `Project_v3_ACTIVE`, `Project_v4_ACTIVE`, `final2`, `latest-new`.
Use Git history/releases or archive folders for old versions.

## Preserve successful project identity

For established series and tools, treat PROJECT_HOME constraints as protected defaults.
Do not redesign visual language, editing grammar, character behavior, architecture, naming or interaction patterns merely because a new conversation/session started.

Meaningful changes require evidence/reason and must be recorded under `CHANGES`. Prefer local experiments over silently changing the whole project.

## Autonomy and approval boundary

- A clear request to build, modify, repair, maintain, or deliver authorizes ordinary in-scope steps through implementation, relevant validation, and the explicitly authorized handoff; do not ask separately for each routine step or stop after the first draft without reason.
- Standing technical autonomy: actual production/development/maintenance tasks authorize choosing skills, creating necessary helpers, testing, and synchronizing publicly suitable code to canonical GitHub paths without separate approval. The same standing authorization covers technical organization, asset routing, working references, handoffs and incremental synchronization within the user's authorized Library/Drive project workspaces. Choose placements by actual access, reuse and transfer cost. Register invocation conditions and maintain the validated CURRENT entry. Follow `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` §3.1; a WAITING tool project may receive task-driven compatible improvements without launching unrelated work.
- Pure explanation, review, or diagnosis remains read-only unless a change is also requested.
- Use project-specific restrictions in PROJECT_HOME. Existing authorized accounts, destinations, and workflows may be reused only within their recorded scope; do not infer new external permissions from broad preference statements.
- Required platform approvals, new charges, new recipients/publication scope, protected-asset deletion, and material scope expansion remain approval boundaries. On an explicit denial, do not route around it.
- Read `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` only when a task involves external actions, repeated approvals, ambiguous authority, or updating these rules; do not load it for routine local edits.

## Work policy

- Prefer the smallest reliable deliverable first.
- Avoid redoing validated work without evidence.
- Inspect existing implementation before changing it.
- Preserve verified working parts.
- Run the smallest relevant test first; expand only if risk warrants it.
- Reproducible cache/intermediate output is not permanent project memory.
- New ideas default to INBOX/WAITING rather than becoming ACTIVE automatically.
- Prefer the existing execution environment and reusable validated work. Routine tasks use the lightest adequate available model/effort consistent with the user's constraints; do not silently start additional chargeable work or repeat completed generation. Stop when acceptance and synchronization are verified. For resource routing, costly/repeated work or maintenance, follow `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` section 8.

## File lifecycle

`INBOX -> ACTIVE -> DELIVERY -> KEEP / DELETE`

At completion, keep the minimum historical sufficient set: the current runnable source, current release/final deliverable, one rollback point only when needed, representative milestone output, concise development lessons, and irreplaceable source/licensing material. After verifying no ACTIVE reference, directly delete obsolete full-version copies, old builds/installers, duplicate archives/exports, stale previews/checkpoints/handoffs, caches, dependency directories, virtual environments, rejected outputs without reuse value, and reproducible intermediates. Archive only material with explicit historical, display, legal, or reproducibility value; uncertainty alone goes to NEEDS-HUMAN, not permanent hoarding.

Maintenance tasks may perform verified low-risk deletions without per-file approval. It must not automatically delete the only irreplaceable source asset, the only final deliverable, current ACTIVE/CURRENT RELEASE dependencies, current runnable source, default branch/current release tag, or material whose ownership/reference status cannot be established. See `00_ProjectOS/STORAGE_AND_RETENTION.md`.

## Transfer budget

Before material file transfer or Drive synchronization, apply `00_ProjectOS/STORAGE_AND_RETENTION.md` section 7: use cloud-to-cloud or native platform operations for assets already in the cloud when available; transfer necessary local-only assets once to the canonical destination. Check cumulative local transfer and proxy-accounted volume against the documented approval thresholds. Unknown routes or sizes must not be presented as zero cost. Protect unsynced unique assets and do not download/re-upload or mirror directories by default. Record material transfer facts in SYNC_BACK, not a separate ledger.

For a request to upload/review using the default procedure (「按默认规程上传审片」), follow the screening subsection of `00_ProjectOS/STORAGE_AND_RETENTION.md` section 7: existing private review site with a lightweight preview, private Drive fallback, Library for compact review notes and frames, and preserve the master. Verify the actual playback path and state estimated local traffic; no duplicate full-video uploads or implied publishing permission.

## End-of-session protocol

Report and/or update:
- `RESULT`
- `CHANGED`
- `TEST`
- `OPEN`
- `NEXT` — exactly one concrete next step
- `SYNC_BACK` — only durable new facts

Do not dump the full execution log into PROJECT_HOME.
