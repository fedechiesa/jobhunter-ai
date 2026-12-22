import { useEffect, useState } from 'react';
import { api } from '../api';
import type { DailyDashboard, OperationPreferences, SyncRun } from '../types';

const date = (value: string | null) =>
  value ? new Date(value).toLocaleString('es-AR') : 'Sin revisión previa';
export function DailyReview({
  version,
  onBest,
}: {
  version: number;
  onBest: (since: string | null) => void;
}) {
  const [summary, setSummary] = useState<DailyDashboard | null>(null);
  const [preferences, setPreferences] = useState<OperationPreferences | null>(null);
  const [history, setHistory] = useState<SyncRun[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [data, controls, runs] = await Promise.all([
          api.dashboard(),
          api.operationSettings(),
          api.syncHistory(),
        ]);
        if (active) {
          setSummary(data);
          setPreferences(controls);
          setHistory(runs);
          setError('');
        }
      } catch (reason) {
        if (active)
          setError(reason instanceof Error ? reason.message : 'No se pudo cargar el resumen.');
      }
    }
    void load();
    const timer = setInterval(() => void load(), 15_000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [version, refresh]);
  async function action(work: () => Promise<unknown>) {
    setBusy(true);
    setError('');
    try {
      await work();
      setRefresh((value) => value + 1);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo guardar.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="daily-review" aria-label="Resumen diario global">
      <div className="section-heading">
        <div>
          <span className="eyebrow">TU REVISIÓN DIARIA</span>
          <h2>En qué concentrarte hoy</h2>
        </div>
        <button
          className="secondary"
          disabled={busy || !summary}
          onClick={() => onBest(summary?.last_reviewed_at ?? null)}
        >
          Ver mejores ofertas nuevas
        </button>
      </div>
      {error && (
        <div role="alert" className="alert error">
          {error}
          <button onClick={() => setRefresh((value) => value + 1)}>Reintentar resumen</button>
        </div>
      )}
      {!summary && !error && <p role="status">Cargando resumen global…</p>}
      {summary && (
        <>
          <div className="stats">
            <div>
              <span>Nuevas desde tu revisión</span>
              <strong>{summary.new_since_review}</strong>
            </div>
            <div>
              <span>Compatibles en el mercado activo</span>
              <strong>{summary.compatible_jobs}</strong>
            </div>
            <div>
              <span>Candidaturas pendientes</span>
              <strong>{summary.pending_applications}</strong>
            </div>
          </div>
          <p className="muted">
            {summary.active_jobs} ofertas activas sin duplicados. Última revisión:{' '}
            {date(summary.last_reviewed_at)}.
          </p>
          <ul className="daily-shortlist">
            {summary.best_new.map((job) => (
              <li key={job.id}>
                <a
                  href={job.apply_url ?? job.url ?? '#opportunities-title'}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {job.title}
                </a>
                <span>
                  {job.company} · {job.location}
                </span>
              </li>
            ))}
          </ul>
          {!summary.best_new.length && (
            <p>
              No hay nuevas ofertas con elegibilidad y seniority suficientemente confirmados. Revisá
              también las oportunidades desafiantes.
            </p>
          )}
          <button
            className="secondary"
            disabled={busy}
            onClick={() => void action(api.markReviewed)}
          >
            Marcar oportunidades revisadas hasta ahora
          </button>
        </>
      )}
      {preferences && (
        <details>
          <summary>Sincronización automática e historial</summary>
          <p className="muted">
            Worker local:{' '}
            {preferences.worker_active
              ? 'activo'
              : 'sin señal reciente; comprobá Estado JobHunter.cmd'}
            .
          </p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              void action(() => api.saveOperationSettings(preferences));
            }}
          >
            <fieldset disabled={busy}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={preferences.auto_sync}
                  onChange={(event) =>
                    setPreferences({ ...preferences, auto_sync: event.target.checked })
                  }
                />
                Buscar periódicamente con el worker local
              </label>
              <label>
                Intervalo en minutos
                <input
                  type="number"
                  min={1}
                  max={10080}
                  value={preferences.interval_seconds / 60}
                  onChange={(event) =>
                    setPreferences({
                      ...preferences,
                      interval_seconds: Number(event.target.value) * 60,
                    })
                  }
                />
              </label>
              <button>Guardar automatización</button>
            </fieldset>
          </form>
          <p className="muted">
            El worker debe estar iniciado en Windows. Con la PC apagada o suspendida no se ejecutan
            búsquedas.
          </p>
          <ol className="run-history">
            {history.map((run) => (
              <li key={run.id}>
                <strong>
                  #{run.id} · {run.status}
                </strong>{' '}
                · {date(run.started_at)}
                <span>
                  {run.source_results.reduce((sum, source) => sum + (source.new ?? 0), 0)} nuevas ·{' '}
                  {run.source_results.filter((source) => source.status === 'error').length} errores
                </span>
                <details>
                  <summary>Resultados por fuente</summary>
                  <ul>
                    {run.source_results.map((source) => (
                      <li key={source.source_id}>
                        {source.provider}/{source.board}: {source.status}
                        {source.error ? ` · ${source.error}` : ''} · {source.new ?? 0} nuevas,{' '}
                        {source.updated ?? 0} actualizadas
                      </li>
                    ))}
                  </ul>
                </details>
              </li>
            ))}
          </ol>
        </details>
      )}
      <details className="manual-careers">
        <summary>Portales corporativos para revisar manualmente</summary>
        <p>
          Estos accesos no se sincronizan automáticamente. Revisá los filtros de Argentina y junior
          en cada portal.
        </p>
        <ul>
          <li>
            <a
              href="https://career.mercadolibre.com/es?country=Argentina"
              target="_blank"
              rel="noopener noreferrer"
            >
              Mercado Libre · Argentina
            </a>
          </li>
          <li>
            <a
              href="https://career.globant.com/?country=AR"
              target="_blank"
              rel="noopener noreferrer"
            >
              Globant · Argentina
            </a>
          </li>
          <li>
            <a
              href="https://www.accenture.com/ar-es/careers/jobsearch"
              target="_blank"
              rel="noopener noreferrer"
            >
              Accenture · búsqueda de empleo
            </a>
          </li>
          <li>
            <a href="https://trabajo.lovelytics.com/" target="_blank" rel="noopener noreferrer">
              Lovelytics · Data &amp; AI
            </a>
          </li>
        </ul>
      </details>
    </section>
  );
}
