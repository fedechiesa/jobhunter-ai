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
- [x] Finish baseline checks and data preservation audit.
- [ ] Complete implementation blocks and record verification below.
- [ ] Push and validate CI; integrate only after successful verification.

## Decisions and known limitations

- A numeric match score is an explainable heuristic, never a hiring probability.
- Public job APIs only; no CAPTCHA evasion, private portals, or application endpoints.
- Missing LLM credentials must not block deterministic local operation.
- Production data must never be used as disposable test fixtures.

## Verification and commits

- Baseline: 135 backend unit tests and 35 frontend tests passed.
- Private PostgreSQL custom-format backup and table-count baseline saved under ignored
  `.local/operational-release/`; 939 jobs, 935 scores, eight sync runs preserved.
- Isolated PostgreSQL tests use port 55433 because another project owns 5433.
  The production launcher uses loopback port 8013; no other project is stopped.
- Backend integration: 182 tests passed, including additive migration checks, per-source
  crash recovery, CV library preservation and per-application CV selection.
- Frontend: 35 existing tests passed after daily review, new tracker labels, asynchronous
  manual discovery and CV selection integration. Additional operational UI tests pending.
- Eighteen public boards configured after live provider verification (eight previously).
  Rejected 404/timeout candidates are not configured. Public talent pipelines are excluded.
- No LLM provider is configured. Confirmed-fact templates remain fully local.
- Implemented migration 0006, persistent worker controls, sync history/checkpoints, global
  review counts, five evidence-based fit bands, broader target role families, additive CV
  documents and nine application states. Production migration not applied yet.
- Windows supervisor and launchers implemented; runtime verification, startup registration,
  full audits, source sync and release integration remain pending.
- Production migration applied transactionally: digests of every pre-existing column in
  all ten data tables matched exactly before/after migration. No historical rows removed.
- Both local CV languages imported privately from copies without author attachments;
  visible page text compared exactly with originals. Original PDFs remain untouched.
  Only facts explicitly stated in the mission were confirmed; other extracted facts stay
  pending. Existing zero years of paid IT experience preserved.
- Frontend expanded to 39 passing tests. Production build succeeds. npm audit: zero
  vulnerabilities; pip-audit: 44 installed distributions, zero known vulnerabilities.
- First independent sync completed with two source errors. Fixed verified upstream cases:
  Ashby 357k-character description and Lever missing/body-only descriptions. New live
  verification: all 18 sources successful, 1,618 public postings before deduplication.
- Windows app is running independently; a second launch kept the same supervisor/API/worker.
  Added Windows process containment after detecting the venv redirector's child process.
  Final stop/restart/crash behavior and second complete synchronization are still pending.
- Dev Command Center opens project folders but has no launch-command configuration.
  Verify its folder action plus the JobHunter launcher; avoid adding command execution
  to another project during this release.
