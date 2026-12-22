# JobHunter AI — Operational Release

## Objective and safeguards

Deliver the existing local application as a reliable daily workflow: real discovery,
explainable matching, reviewed application preparation, tracking, and Windows operation.
Preserve all existing profiles, CVs, jobs, scores, applications, and history. Never submit
an application or send a message automatically. Keep private inputs, database backups,
credentials, and generated application content outside Git.

## Starting point

- Base: `main`, commit `512ebae`; working tree clean.
- Working branch: `codex/operational-release`.
- Existing: FastAPI/PostgreSQL, public Greenhouse/Lever/Ashby providers, source cooldowns,
  synchronization advisory lock, deterministic Argentina-aware assessment, application
  tracker, private master CV review, versioned human-approved drafts, React dashboard.
- Eight configured public boards. Existing functionality will be extended, not rebuilt.
- PostgreSQL Docker engine was not available at initial inspection. Python 3.12 virtual
  environment and an ignored portable Node 24 installation are present.

## Execution plan

1. **Audit and baseline:** inspect current contracts and runtime, run existing checks,
   inventory private inputs and preserved data without exposing content, restore local
   database availability, and capture a private preservation baseline.
2. **Real discovery:** verify and expand public boards, preserve safe HTTP limits and
   independent failures, improve repeatable source audit and synchronization evidence.
3. **Matching and daily review:** improve evidence-based seniority/requirements matching,
   add actionable compatibility bands and global dashboard counts, and track review state.
4. **Application workflow:** integrate discovery, original descriptions, CV selection,
   preparation, editing, approval, and the requested tracking states without deleting data.
5. **Independent operation:** consolidate configurable scheduling, interruption recovery,
   Windows start/status/stop and user-level autostart; verify Dev Command Center launch.
6. **Release verification:** backend/frontend tests, lint/format/build, dependency audits,
   isolated migration and PostgreSQL integration, real-provider run, and functional E2E.
7. **Delivery:** documentation and small commits; push branch, verify GitHub CI, and only
   merge if checks pass and no conflicting remote work is present.

## Status

- [x] Read the operational mission and inspect repository identity and initial state.
- [x] Create the working branch.
- [ ] Finish baseline checks and data preservation audit.
- [ ] Complete implementation blocks and record verification below.
- [ ] Push and validate CI; integrate only after successful verification.

## Decisions and known limitations

- A numeric match score is an explainable heuristic, never a hiring probability.
- Public job APIs only; no CAPTCHA evasion, private portals, or application endpoints.
- Missing LLM credentials must not block deterministic local operation.
- Production data must never be used as disposable test fixtures.

## Verification and commits

Pending baseline execution. Each implementation block will update this file with exact
commands, outcomes, remaining issues, and the next action needed to resume the work.
