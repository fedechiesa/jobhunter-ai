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
- [x] Complete implementation blocks and record verification below.
- [x] Push and validate implementation CI; final integration follows the documented gate.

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

### Operational verification update

- Migration and private CV preparation complete. Current original-row counts only grew;
  old records and histories remain available. No private data added to tracked files.
- Browser E2E passed after correcting production-origin configuration. A real candidate
  and pending draft remain for review, with zero real submissions and zero approvals.
- Extended BI/data/QA technology detection after seeing a real Power BI requirement.
- Resumed run completed successfully across all 18 sources. Normal stop, duplicate-start,
  supervisor crash cleanup and restart verified. User autostart enabled without a task.
- Latest local checks: 188 backend tests and 40 frontend tests passed, lint/format/build
  pass, zero known vulnerabilities in both dependency audits. Final async-lock test added.
- Next: final full-suite check, update validation evidence, privacy review, publish branch,
  observe Actions and integrate only with green CI and an unchanged remote base.

### Final local checks

- Final backend suite: 190 passed. Frontend: 40 passed. Ruff and Prettier clean;
  TypeScript checks and production build pass. Both audits show zero known vulnerabilities.
- Browser verified the BI gap correction (Power BI/ETL unconfirmed, SQL confirmed), stale
  draft detection, Spanish/English CV selection, two unapproved draft versions, and manual
  asynchronous discovery. The candidate remains in preparation; nothing was submitted.
- Fixed Spanish benefits headings being treated as mandatory requirements. Scoring and
  classification versions now identify the operational rules explicitly.
- Windows supervisor launch now detaches from a disposable caller process job using the
  separation flag permitted by Windows; child containment remains limited to our API/worker.
- Remaining release gate: publish branch, verify Actions, confirm unchanged remote main,
  then integrate and report the final runtime and Git state.

### Publication evidence and continuation

- Published PR: https://github.com/fedechiesa/jobhunter-ai/pull/2
- Implementation head `3cecc2a`: push and PR Actions both successful, including isolated
  PostgreSQL migrations/tests and frontend build/audit. No remote main changes detected.
- Runtime: 1,618 active distinct postings; 1,988 retained jobs/scores; nine challenging
  geography-compatible offers, zero high/good fully confirmed. Latest sync succeeded for
  all 18 sources. Two CVs and two unapproved drafts remain private; zero submissions.
- Detached launch configured; initiating CLI exits while API/worker stay healthy. Host job
  membership cannot establish full separation from host process management. HKCU autostart
  is enabled; a full login/reboot was not forced. No other project modified.
- Implementation commits: `0ff0a75` plan; `a3583a9` backend/CV preservation; `c66e642` UI;
  `f451bf1` real-feed/fit corrections; `9717fef` Windows runtime; `3cecc2a` final fixes.
- Documentation follow-up records these observed results. Latest integration status and
  merge SHA are available on PR #2; merge only after this follow-up's own CI succeeds.
- Next user action: review the remaining CV/profile facts and the candidate's requirements,
  edit and approve a suitable draft, then apply manually in the employer's portal.

### Follow-up after an actual desktop host update

- PR #2 merged as `a6f7d22`; main's post-merge CI succeeded. Working tree was clean.
- The host update interrupted Docker Desktop. JobHunter's supervisor/API/worker remained
  alive with the same IDs; PostgreSQL was unavailable, so final delivery was held.
- Isolated branch `codex/operational-runtime-recovery`: repeated start now checks database
  health and restores Docker/PostgreSQL without replacing the existing app/heartbeat.
  Docker starts detached from the app group; status reports API and database separately.
- Added a regression for dependency recovery with unchanged IDs/state and zero duplicate
  app processes. Validate against the actual interrupted state, then CI and safe integration.
