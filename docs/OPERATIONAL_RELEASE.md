# Operational Release

JobHunter runs locally for one Windows user. The production UI, API and independent
periodic worker do not depend on Codex, Vite, a paid service, or an LLM subscription.
Nothing submits applications, emails or messages. Openings are read from public APIs;
the user applies in the employer's original portal.

## Installation and daily launch

Requirements: Git, Python 3.12+, Docker Desktop, and Node 22.12+ or 24+ for building the UI.
Use the existing `.env` and PostgreSQL volume when updating an installation. Never replace
an existing `.env` or run `docker compose down -v` against valuable data.

For a fresh installation, from the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -c backend/constraints.txt -e './backend[dev]'
.venv\Scripts\python.exe scripts/setup_env.py
npm --prefix frontend ci
npm --prefix frontend run build
.venv\Scripts\python.exe scripts/windows_app.py start --open
```

For daily use, double-click `Iniciar JobHunter.cmd`. It starts the existing Docker database,
applies pending Alembic upgrades, serves the production build at `http://127.0.0.1:8013`,
and starts the worker. It does not start another instance when its OS lock is already held.
It never terminates another application's port owner. A missing build or occupied port
produces a local error. Python and Docker remain runtime requirements; Node is only needed
when rebuilding after an update.

If Docker Desktop closes while JobHunter remains active, open `Iniciar JobHunter.cmd` again.
It checks database health, restores the existing PostgreSQL service and retains the running
API/worker and their IDs. `status` reports API and database health separately. Docker Desktop
is launched separately from the application process group.

Production browser requests always use the UI's own origin. `VITE_API_BASE_URL` applies
only to Vite development, so an old development `.env` cannot redirect production to a
different local project. The launcher restricts CORS and listening to loopback.

```powershell
.venv\Scripts\python.exe scripts/windows_app.py status
.venv\Scripts\python.exe scripts/windows_app.py stop
.venv\Scripts\python.exe scripts/windows_app.py enable-autostart
.venv\Scripts\python.exe scripts/windows_app.py disable-autostart
```

User autostart uses the `JobHunterAI` value in `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
No administrator privileges or scheduled task are needed. It starts a hidden supervisor at
login, without opening browser tabs. Disabling autostart leaves the current instance running;
use `stop` to close it. Closing a browser tab leaves discovery working. Windows sleep/shutdown
pauses discovery; it does not wake the PC. Docker must be usable by the current user.

The supervisor heartbeat, process IDs and diagnostic log live in ignored `.local/runtime/`.
The worker polls persisted controls every five seconds. If an operation fails, check
`Estado JobHunter.cmd`, `.local/runtime/launcher.log`, source errors and PostgreSQL health.
Stop/start preserves data and resumes committed source checkpoints from an interrupted run.

## Daily workflow

1. Read global new/active counts and the shortlist since the last explicit review. The
   shortlist can include challenging opportunities with confirmed geography; examine the
   evidence and the original requirements. The compatible count includes only high/good bands.
2. Use **Sincronizar ahora** for an asynchronous manual search. Progress and source errors
   update automatically. The PostgreSQL advisory lock serializes API and worker runs.
3. Filter by geography, seniority, fit band, source, date, score and availability. Filters
   persist in this browser. An absent posting becomes *potentially inactive* only after a
   complete successful source response. It remains in history.
4. Save a real offer as a candidate. Read the complete original description, strengths,
   unknowns and gaps. Select the appropriate reviewed CV in **CV para esta candidatura**.
5. Prepare, edit and save a named presentation. English CV selection generates English
   templates. Extracted facts remain pending until explicitly confirmed. Projects and study
   do not become years of paid IT experience. Conflicting language evidence blocks approval.
6. Approve a draft only after human review. Changed CV/job/profile evidence makes old drafts
   stale and requires renewed review. Open the original employer portal to apply manually.
   Then record the real status/date. No status change sends an application.
7. Use **Marcar oportunidades revisadas hasta ahora** only when you have finished reviewing;
   it changes the boundary for new opportunities without deleting jobs.

The nine statuses are Nueva, Interesante, Preparando postulación, Lista para postular,
Postulada, Entrevista, Rechazada, Descartada and Oferta recibida. Historical status codes
and events remain intact.

## Sources and interpretation

The configured automated feeds are Canonical, dLocal, Ashby, Sezzle, Despegar, Silver.dev,
RYZ Labs, Mutt Data, Aleph, Belvo, Anyone AI, Truelogic, GitLab, ElevenLabs, Linear, Mercor,
LiveKit and Grafana Labs. [Public verification and endpoints](OPERATIONAL_SOURCE_AUDIT.json)
records live counts before cross-source deduplication. Feed presence does not mean a company
currently has junior roles eligible from Argentina. Empty valid feeds are allowed; explicit
talent pools/future-opportunity forms are excluded. Feeds can change after validation.

Mercado Libre, Globant, Accenture and Lovelytics have manual corporate portal links in the
dashboard. This release does not claim automated coverage of those portals or banks with
unverified interfaces. It never bypasses access controls or CAPTCHAs.

Provider reads have bounded response sizes, timeouts, retries and delays. Lever body-only
descriptions are supported; absent descriptions remain explicitly unknown. Ashby descriptions
are preserved up to 1,000,000 characters within a 10 MB feed-response budget. An invalid
snapshot fails independently and cannot expire an entire board's jobs accidentally.

Matching is deterministic and conservative. It identifies required/desirable mentions,
confirmed skills, relevant confirmed projects, seniority/experience and geographical/language
evidence. Missing experience requirements are not treated as zero years. Five fit bands
guide ordering; the numeric skill/experience/location score is a heuristic, never a hiring
probability. Education equivalence and ambiguous requirements still need human judgment.

No LLM provider is configured in this installation. Local confirmed-fact templates provide
the full preparation workflow without transferring CVs to an AI service.

## Privacy, migration and Dev Command Center

PDFs, extracted facts, drafts, profile data and backups are private and excluded from Git.
CV import retains its bounded isolated extraction and rejects encrypted/active/embedded
content. If an authoring tool embeds attachments, export a clean private PDF and compare
its visible text before import; retain the original. Never place either PDF in the repository.
Adding another document preserves existing CVs and drafts. Explicit replacement/deletion
still requires revision checks and explains its effect on that document's dependent drafts.

Migration 0006 adds controls, CV metadata/selection and statuses. Original IDs and data are
preserved. Its downgrade refuses to discard extra CVs or new status values silently. Back up
PostgreSQL privately before upgrading. Tests use a separate `_test` database and UUID schema;
production is never used as disposable test data.

Dev Command Center's current catalog already includes this repository. Its existing **Carpeta**
action opens the project; double-click `Iniciar JobHunter.cmd` there. The current DCC version
does not expose a per-project arbitrary-command launcher. No other project's source code or
catalog entries were modified to pretend that feature exists.

## Verification

See [release validation](OPERATIONAL_VALIDATION.md) for the final test, runtime, preservation
and CI evidence, and [work log](../WORK_PROGRESS.md) for continuation state.
