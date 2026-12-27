# CODEX_HANDOFF_TEMPLATE

**UPDATED:** 2026-12-28

> Purpose: bridge a ChatGPT cloud project into a Codex/local execution session without relying on shared chat history.
> Default: use the compact handoff below with the canonical PROJECT_HOME. The full recovery template is only for first setup or when PROJECT_HOME is missing or inaccessible.

## A. Normal handoff — default

```text
PROJECT_ID: <existing project ID>
DELTA: <only new or changed facts; otherwise none>
TASK: <one concrete in-scope objective>
ACCEPTANCE: <observable completion and validation criteria>
```

Read the matching PROJECT_HOME and task-specific files; do not copy its unchanged identity, constraints, history, or source map into every handoff.

For external actions, add one sentence only when relevant:

```text
AUTH_SCOPE: <already authorized platform/account, objects, actions/destinations, and review gates that still apply>
```

AUTH_SCOPE records existing authority; it does not grant new access or remove platform approval. Reuse clear current authorization and project restrictions without reconfirming every routine step. Consult `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` when authority is ambiguous or external actions require it.

Finish with [RESULT / CHANGED / TEST / OPEN / NEXT / SYNC_BACK](CODEX_SYNC_BACK_TEMPLATE.md). Sync durable changes only.

## B. Full recovery handoff — first setup or unavailable PROJECT_HOME only

Keep this section self-contained enough to recover the project; do not make it the default form for normal follow-up work.

### 0. Identity
- Project ID: <CT-xx / IP-xx / SW-xx / OPS-xx / LAB-xx>
- Project name: <name>
- Track / business branch: <EP / subproject / track>
- Handoff version: <YYYY-MM-DD HH:mm>
- Source: ChatGPT cloud project
- Target: Codex/local desktop execution
- Business status: ACTIVE / WAITING / DONE / ARCHIVE
- Sync status (when relevant): SYNCED / UNSYNCED / NEEDS-HUMAN

### 1. One-sentence mission
<What this project is trying to achieve.>

### 2. Why this project exists
- Audience/user value:
- Core experience/result:
- What must remain recognizable across iterations:

### 3. Immutable constraints (DO NOT BREAK)
These are established project invariants. Do not change them merely because another implementation seems cleaner.
1. <visual / narrative / technical invariant>
2. <style / architecture / naming invariant>
3. <compatibility / output invariant>

If a constraint seems genuinely harmful, do not silently replace it. Record the conflict and propose a change separately.

### 4. Current project state
#### Completed
- <done item>

#### Working / verified baseline
- <what currently works and should be preserved>

#### Known problems
- <problem + evidence>

#### Current ACTIVE version
- <single active version / branch / folder>

#### Current NEXT
- <one next task with its trigger, or NONE when complete>

### 5. This Codex session: objective
Complete the following task in this session:

<clear task statement>

Priority order:
1. <must>
2. <should>
3. <nice to have>

Do not broaden scope unless required to finish the objective.

### 6. Inputs and locations
#### Local
- <path>

#### GitHub
- Repository: <owner/repo>
- Relevant path/branch: <path>

#### Google Drive
- <folder/file reference>

#### Library / reference material
- <project home / style guide / notes>

If a referenced asset is missing, first search the listed canonical location. Do not create duplicate substitute assets unless necessary.

### 7. Execution instructions
1. Read PROJECT_HOME / project rules if available; when unavailable, use this full recovery handoff and record the missing canonical entry under OPEN.
2. Inspect the existing implementation before changing anything.
3. Preserve verified working parts.
4. Make the smallest coherent change that satisfies the objective.
5. Test/preview the result where possible.
6. Fix regressions introduced by this session.
7. Do not create parallel “final/final2/latest/new” versions. Maintain one ACTIVE output.
8. Before any formal upload or delivery, apply `00_ProjectOS/FILE_NAMING_AND_ROUTING.md`:
   - determine Project ID;
   - determine TRACK (business branch, not Git branch);
   - determine MODULE;
   - determine ROLE;
   - rename locally to `<PROJECT_ID>__<TRACK>__<MODULE>__<ROLE>[__<SPEC>].<ext>`;
   - only then upload to the canonical platform.
9. Route software source/config/tests/docs/history to GitHub. Do not upload repo/source ZIP snapshots to Drive when GitHub is the canonical source.
10. Route large irreplaceable media, editable creative projects, masters and final media deliverables to Drive.
11. If a file's project/track/module cannot be determined confidently, do not guess. Use `UNASSIGNED__...` in `99_待整理` and report NEEDS-HUMAN.
12. Before handoff, extract the minimum historical sufficient set and remove verified obsolete builds, duplicate exports, stale previews/checkpoints/handoffs, caches, dependency folders and reproducible intermediates.

### 8. Acceptance criteria
The task is complete only when:
- [ ] <observable criterion>
- [ ] <observable criterion>
- [ ] Existing verified behavior still works.
- [ ] Every new formal deliverable has a canonical filename carrying Project / Track / Module / Role.
- [ ] Output is placed in the correct canonical platform and location.
- [ ] Large content/media outputs are not misfiled into software projects merely because a tool such as AgentCut/Remotion was used.
- [ ] No unnecessary duplicate versions are left behind.
- [ ] Current runnable source, current release/final output, irreplaceable assets and any required rollback point remain intact.
- [ ] Cleanup performed or unresolved ownership/reference risk is listed under OPEN / NEEDS-HUMAN.

### 9. Output protocol
At the end, report only:
1. RESULT — what was completed.
2. CHANGED — files/components changed.
3. TEST — what was actually tested and result.
4. OPEN — remaining known issues, if any.
5. NEXT — one action with any trigger, or NONE if complete.
6. SYNC_BACK — verified destinations and remaining gaps. Keep private links, file IDs and receipts in the authorized private handoff. Use public-safe locators in GitHub.

If code was changed, commit/push it to the canonical GitHub repository when authorized and appropriate. If a large media deliverable was produced, place it in the canonical Drive ACTIVE/delivery folder. Software source or repo snapshots must not be duplicated to Drive merely for handoff.

### 10. Stop conditions
Pause only the affected step and record what is missing if:
- a required canonical input cannot be found;
- continuing would irreversibly destroy or replace a protected verified baseline without authorization; authorized revisions should preserve any required rollback point;
- the task requires a major design decision not specified here;
- the project/track/module identity of a deliverable cannot be determined reliably;
- an external credential/permission is genuinely required.

Continue independent work in scope. Report remaining blockers and preserve unsynced work.
