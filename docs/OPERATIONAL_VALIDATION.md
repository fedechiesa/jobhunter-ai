# Operational release validation

## Local evidence

- Starting production baseline: 939 jobs, 935 scores, eight sync runs and one profile.
  A private custom-format PostgreSQL backup was taken before writes.
- Migration 0006: in one transaction, hashes of every original column in all ten data
  tables matched before/after upgrade. Alembic schema check passed. No original row removed.
- Backend full suite: 190 tests passed, including asynchronous manual-sync locking,
  Spanish requirement boundaries, migration preservation and crash checkpoints.
- Frontend: 40 tests passed; TypeScript lint, Prettier check and production Vite build pass.
- Dependency verification: `pip check` clean; pip-audit checked 44 installed distributions
  with no known vulnerabilities; npm audit reports zero vulnerabilities.
- PostgreSQL integration and migration reversibility use a disposable UUID schema in a
  separate test database. No production downgrade or reset was performed.
- Public feeds: 18 successfully verified; the public audit recorded 1,618 postings before
  cross-source deduplication. Counts vary as employers update boards. Evidence endpoints
  and per-source counts are in `OPERATIONAL_SOURCE_AUDIT.json`.
- Runtime synchronization recovered committed source checkpoints after an intentional
  stop and completed with 18 successful source results and no errors.
- Windows start and repeated start reused one instance. Normal stop released API and
  worker, preserved PostgreSQL, and permitted restart. A simulated supervisor crash left
  zero owned descendants; startup recovered normally. Current-user autostart enabled.
- Browser E2E against production build: real jobs/filtering, both private CV languages,
  candidate creation, CV selection, English presentation, saved unapproved draft, tracking
  status/history and reload. No employer portal submission or external communication.
- Dev Command Center catalog entry verified read-only. Its supported folder action leads
  to the project launcher. No direct command-launch feature exists in that DCC version.

## Corrections found through real data and UI

- Production always calls its own API origin; development `.env` cannot target another
  local application. Added a regression test for the detected port-8000 configuration bug.
- Preserve Ashby's long public description (357k characters) within a 1 MB description
  limit and 10 MB response budget. Support Lever body-only and absent descriptions without
  inventing requirements or treating an invalid snapshot as an empty successful board.
- Explicitly exclude future-opportunity/talent-pool listings from active job discovery.
- Detect BI/data/QA technologies, including Power BI, Excel, ETL, Airflow and testing tools,
  so skill gaps are not silently omitted. Unconfirmed profile/PDF facts award no skill credit.
- Unknown required experience awards no experience points and stays visibly unknown.
- Use exact original values/IDs during preservation checks despite additive columns.
- Windows child process containment covers the venv redirector and actual Python process.

## Honest limits

- No LLM credentials configured; local reviewed-fact templates work without an LLM.
- Corporate portals linked for manual review are not advertised as automated feeds.
- No high/good opportunity was fully confirmed in this capture. Nine geography-compatible
  challenging opportunities remained for human review; unknown requirements and pending
  facts are not automatically accepted to inflate that count.
- Extracted education, project context, language levels and remaining skills still require
  user review. Only explicit facts from the user's request were confirmed automatically.
- One real candidate and two unapproved drafts were retained from the functional test. No
  application was marked as sent, and no draft was approved on the user's behalf.
- Desktop sleep/offline periods pause collection. Autostart was registered and verified;
  a full Windows sign-out/reboot was intentionally not forced during the session.

## Final checks and GitHub

- Final implementation commit: `3cecc2a`; six implementation/progress commits on
  `codex/operational-release`, based on unchanged `main` at `512ebae`.
- [PR #2](https://github.com/fedechiesa/jobhunter-ai/pull/2) contains the release and its live
  integration status. Both [push checks](https://github.com/fedechiesa/jobhunter-ai/actions/runs/51102182428)
  and [PR checks](https://github.com/fedechiesa/jobhunter-ai/actions/runs/51102273010) passed
  for the implementation commit, including all backend/frontend checks on Linux.
- Final production snapshot: 1,988 retained job records and scores; 1,618 active distinct
  postings; nine geography-compatible challenging opportunities; zero fully confirmed
  high/good matches. Two private CV documents, one candidate in preparation and two
  unapproved draft versions. Latest completed sync: all 18 sources successful.
- Current-user autostart, API health and fresh supervisor/worker heartbeat verified.
  Detached launch is configured and the initiating CLI returns while the app stays healthy.
  The host still reports Windows job membership, so it is not used as proof of complete
  separation from host process management. A full login/reboot was not forced.
- This documentation follow-up does not change runtime behavior. Integration remains
  conditional on its own latest CI checks and the absence of conflicting remote changes.

## Host-update recovery follow-up

An actual desktop host update left the same JobHunter supervisor, API and worker alive,
while Docker Desktop exited. The API correctly reported PostgreSQL unavailable. The
launcher now checks database health on repeated start, restores only the existing database
dependency and preserves the application instance/heartbeat. Docker starts detached from
the application group. A regression test covers recovery without duplicate processes or
manifest replacement. This follow-up is validated separately from the original release.
