import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { api } from '../api';
import { CandidateAssistant } from './CandidateAssistant';
import { CVSelector } from './CVSelector';
import type {
  ApplicationDetail,
  ApplicationFields,
  ApplicationStatus,
  ApplicationSummary,
} from '../types';

const statusLabels: Record<ApplicationStatus, string> = {
  new: 'Nueva',
  saved: 'Interesante',
  review: 'Preparando postulación',
  ready: 'Lista para postular',
  applied: 'Postulada',
  interview: 'Entrevista',
  rejected: 'Rechazada',
  closed: 'Descartada',
  offer: 'Oferta recibida',
};
const statuses = Object.keys(statusLabels) as ApplicationStatus[];
const fieldLabels: Record<keyof ApplicationFields, string> = {
  cv_id: 'CV seleccionado',
  status: 'Estado',
  applied_on: 'Fecha de postulación',
  next_action: 'Próxima acción',
  next_action_on: 'Fecha de próxima acción',
  notes: 'Notas de candidatura',
  draft: 'Borrador de presentación',
};

function dateLabel(value: string) {
  return new Date(`${value}T00:00:00`).toLocaleDateString('es-AR');
}

function OriginalLink({ job }: { job: ApplicationSummary['job'] }) {
  const url = [job.apply_url, job.url].find((value) => value && /^https?:\/\//i.test(value));
  return url ? (
    <a className="source-link" href={url} target="_blank" rel="noopener noreferrer">
      Abrir oferta original ↗
    </a>
  ) : (
    <span className="muted">Oferta sin enlace original</span>
  );
}

interface TrackerProps {
  onReviewCV?: () => void;
  preparationVersion: number;
  items: ApplicationSummary[] | null;
  error: string;
  selected: number | null;
  onSelect: (id: number | null) => void;
  onSaved: (item: ApplicationSummary) => void;
  onRetry: () => void;
}

export function ApplicationTracker({
  onReviewCV,
  preparationVersion,
  items,
  error,
  selected,
  onSelect,
  onSaved,
  onRetry,
}: TrackerProps) {
  const [filter, setFilter] = useState<ApplicationStatus | ''>('');
  const visible = items?.filter((item) => !filter || item.status === filter);
  return (
    <section className="workspace tracker" aria-labelledby="applications-title">
      <div className="section-heading">
        <div>
          <span className="eyebrow">SEGUIMIENTO PERSONAL</span>
          <h2 id="applications-title" tabIndex={-1}>
            Mis postulaciones
          </h2>
        </div>
      </div>
      {error && (
        <div className="alert error" role="alert">
          <p>{error}</p>
          <button type="button" onClick={onRetry}>
            Reintentar postulaciones
          </button>
        </div>
      )}
      {!items && !error && <p role="status">Cargando postulaciones…</p>}
      {items && (
        <ul className="tracker-counts" aria-label="Cantidad por estado">
          {statuses.map((status) => (
            <li key={status}>
              <span>{statusLabels[status]}</span>
              <strong>{items.filter((item) => item.status === status).length}</strong>
            </li>
          ))}
        </ul>
      )}
      {selected !== null ? (
        <ApplicationPreparation
          onReviewCV={onReviewCV}
          version={preparationVersion}
          key={selected}
          id={selected}
          onSaved={onSaved}
          onClose={() => onSelect(null)}
        />
      ) : visible && items?.length ? (
        <>
          <label className="tracker-filter">
            Filtrar postulaciones
            <select
              value={filter}
              onChange={(event) => setFilter(event.target.value as ApplicationStatus | '')}
            >
              <option value="">Todos los estados</option>
              {statuses.map((status) => (
                <option key={status} value={status}>
                  {statusLabels[status]}
                </option>
              ))}
            </select>
          </label>
          {!visible.length && <p>No hay candidaturas en este estado.</p>}
          <ul className="tracker-list">
            {visible.map((item) => (
              <li key={item.id}>
                <div>
                  <h3>{item.job.title}</h3>
                  <p>
                    {item.job.company} · {statusLabels[item.status]}
                  </p>
                  {item.applied_on && <p>Fecha de postulación: {dateLabel(item.applied_on)}</p>}
                  {(item.next_action || item.next_action_on) && (
                    <p>
                      <strong>Próxima acción:</strong> {item.next_action}
                      {item.next_action_on && ` · ${dateLabel(item.next_action_on)}`}
                    </p>
                  )}
                </div>
                <div className="tracker-links">
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => onSelect(item.id)}
                    aria-label={`Preparar candidatura para ${item.job.title}`}
                  >
                    Preparar candidatura
                  </button>
                  <OriginalLink job={item.job} />
                </div>
              </li>
            ))}
          </ul>
        </>
      ) : (
        items && (
          <p className="muted">
            Guardá una oportunidad como candidata desde el listado de ofertas.
          </p>
        )
      )}
    </section>
  );
}

interface PreparationProps {
  onReviewCV?: () => void;
  version: number;
  id: number;
  onSaved: (item: ApplicationSummary) => void;
  onClose: () => void;
}

function ApplicationPreparation({ id, version, onSaved, onClose, onReviewCV }: PreparationProps) {
  const [application, setApplication] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api.application(id).then(
      (result) => {
        if (active) setApplication(result);
      },
      (reason: Error) => {
        if (active) setError(reason.message);
      },
    );
    return () => {
      active = false;
    };
  }, [id, attempt]);

  if (application)
    return (
      <PreparationForm
        onReviewCV={onReviewCV}
        initial={application}
        version={version}
        onSaved={onSaved}
        onClose={onClose}
      />
    );
  return (
    <div>
      <button type="button" className="secondary" onClick={onClose}>
        Volver a mis postulaciones
      </button>
      {error ? (
        <div role="alert" className="alert error">
          <p>{error}</p>
          <button
            type="button"
            onClick={() => {
              setError('');
              setAttempt(attempt + 1);
            }}
          >
            Reintentar preparación
          </button>
        </div>
      ) : (
        <p role="status">Cargando candidatura…</p>
      )}
    </div>
  );
}

function editableFields({
  status,
  applied_on,
  next_action,
  next_action_on,
  notes,
  draft,
}: ApplicationDetail): ApplicationFields {
  return { status, applied_on, next_action, next_action_on, notes, draft };
}

function PreparationForm({
  onReviewCV,
  version,
  initial,
  onSaved,
  onClose,
}: Omit<PreparationProps, 'id'> & { initial: ApplicationDetail }) {
  const [application, setApplication] = useState(initial);
  const [fields, setFields] = useState(() => editableFields(initial));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const job = application.job;
  const changes = Object.fromEntries(
    Object.entries(fields).filter(
      ([key, value]) => application[key as keyof ApplicationFields] !== value,
    ),
  );
  const dirty = Object.keys(changes).length > 0;

  function change<K extends keyof ApplicationFields>(key: K, value: ApplicationFields[K]) {
    setFields((current) => ({ ...current, [key]: value }));
    setMessage('');
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!dirty || busy) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const result = await api.updateApplication(application.id, {
        ...changes,
        expected_updated_at: application.updated_at,
      });
      setApplication(result);
      setFields(editableFields(result));
      onSaved(result);
      setMessage('Cambios de candidatura guardados.');
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo guardar la candidatura.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="editor application-preparation">
      <button type="button" className="secondary" disabled={busy} onClick={onClose}>
        {dirty ? 'Descartar cambios y volver' : 'Volver a mis postulaciones'}
      </button>
      <h3>Preparar candidatura · {job.title}</h3>
      <p>
        {job.company} · {job.location || 'Ubicación sin especificar'}
      </p>
      <OriginalLink job={job} />
      {job.requirements_inferred && (
        <p className="muted">
          Las tecnologías del aviso fueron detectadas por reglas y pueden incluir menciones
          opcionales.
        </p>
      )}
      <details>
        <summary>Leer descripción completa de la oferta</summary>
        <p className="job-description">{job.description}</p>
      </details>
      <CandidateAssistant
        key={application.cv_id ?? 'default'}
        applicationId={application.id}
        version={version}
        onReviewCV={onReviewCV}
      />
      <CVSelector
        application={application}
        onSaved={(item) => {
          setApplication(item);
          onSaved(item);
        }}
      />
      <form onSubmit={(event) => void save(event)} aria-label="Editar candidatura">
        <fieldset disabled={busy}>
          <div className="form-grid">
            <label>
              {fieldLabels.status}
              <select
                value={fields.status}
                onChange={(event) => change('status', event.target.value as ApplicationStatus)}
              >
                {statuses.map((status) => (
                  <option key={status} value={status}>
                    {statusLabels[status]}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {fieldLabels.applied_on}
              <input
                type="date"
                value={fields.applied_on ?? ''}
                onChange={(event) => change('applied_on', event.target.value || null)}
              />
            </label>
            <label>
              {fieldLabels.next_action}
              <input
                maxLength={500}
                value={fields.next_action}
                onChange={(event) => change('next_action', event.target.value)}
              />
            </label>
            <label>
              {fieldLabels.next_action_on}
              <input
                type="date"
                value={fields.next_action_on ?? ''}
                onChange={(event) => change('next_action_on', event.target.value || null)}
              />
            </label>
          </div>
          <label>
            {fieldLabels.notes}
            <textarea
              rows={4}
              maxLength={10000}
              value={fields.notes}
              onChange={(event) => change('notes', event.target.value)}
            />
          </label>
          {fields.draft && (
            <label>
              {fieldLabels.draft}
              <span className="muted">
                Borrador previo. Las nuevas versiones se preparan con el asistente.
              </span>
              <textarea
                rows={7}
                maxLength={10000}
                value={fields.draft}
                onChange={(event) => change('draft', event.target.value)}
              />
            </label>
          )}
          <button type="submit" className="primary" disabled={!dirty}>
            {busy ? 'Guardando…' : 'Guardar candidatura'}
          </button>
        </fieldset>
        {error && (
          <p role="alert" className="alert error">
            {error}
          </p>
        )}
        {message && (
          <p role="status" className="alert success">
            {message}
          </p>
        )}
      </form>
      <details>
        <summary>Historial de cambios ({application.history.length})</summary>
        <ol>
          {application.history.map((event) => (
            <li key={event.id}>
              <time dateTime={event.created_at}>
                {new Date(event.created_at).toLocaleString('es-AR')}
              </time>
              {' · '}
              {event.previous_status === null
                ? 'Candidatura guardada'
                : event.previous_status !== event.status
                  ? `${statusLabels[event.previous_status]} → ${statusLabels[event.status]}`
                  : 'Candidatura editada'}
              {event.changed_fields.length > 0 &&
                ` · ${event.changed_fields.map((key) => fieldLabels[key]).join(', ')}`}
            </li>
          ))}
        </ol>
      </details>
    </div>
  );
}
