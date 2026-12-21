import { useEffect, useState } from 'react';
import { api } from '../api';
import type { ApplicationDraft, Preparation } from '../types';

const statusLabels = {
  accredited: 'Acreditado',
  partial: 'Parcialmente cubierto',
  unknown: 'Por confirmar',
  missing: 'Sin evidencia',
};

export function CandidateAssistant({
  applicationId,
  version,
  onReviewCV,
}: {
  applicationId: number;
  version: number;
  onReviewCV?: () => void;
}) {
  const [preparation, setPreparation] = useState<Preparation | null>(null);
  const [drafts, setDrafts] = useState<ApplicationDraft[]>([]);
  const [selected, setSelected] = useState<ApplicationDraft | null>(null);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [reviewed, setReviewed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setPreparation(null);
    setSelected(null);
    setEditing(false);
    setBody('');
    setTitle('');
    setError('');
    Promise.all([api.preparation(applicationId), api.drafts(applicationId)])
      .then(([result, versions]) => {
        if (active) {
          setPreparation(result);
          setDrafts(versions);
        }
      })
      .catch((reason: Error) => {
        if (active) setError(reason.message);
      });
    return () => {
      active = false;
    };
  }, [applicationId, version, attempt]);
  const dirty = selected ? title !== selected.title || body !== selected.body : editing;

  async function act(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await action();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo guardar el borrador.');
    } finally {
      setBusy(false);
    }
  }
  function saved(result: ApplicationDraft) {
    setSelected(result);
    setTitle(result.title);
    setBody(result.body);
    setReviewed(false);
    setDrafts((current) => [result, ...current.filter((draft) => draft.id !== result.id)]);
  }
  async function copy(text: string) {
    await navigator.clipboard.writeText(text);
    setNotice('Texto copiado.');
  }

  return (
    <section className="candidate-assistant" aria-label="Asistente de candidatura">
      <h4>Asistente de candidatura</h4>
      {onReviewCV && (
        <button type="button" className="secondary" onClick={onReviewCV}>
          Revisar CV y perfil
        </button>
      )}
      <p>
        Prepará una presentación con los datos confirmados de Mi perfil y del CV maestro. Podés
        revisar el CV desde Mi perfil.
      </p>
      {error && (
        <p className="alert error" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="alert success" role="status">
          {notice}
        </p>
      )}
      <button
        type="button"
        className="secondary"
        disabled={busy}
        onClick={() => setAttempt((value) => value + 1)}
      >
        {dirty ? 'Descartar edición y actualizar evidencia' : 'Actualizar evidencia y versiones'}
      </button>
      {!preparation && !error && <p role="status">Comparando requisitos y datos confirmados…</p>}
      {preparation && (
        <>
          {preparation.conflicts.map((conflict) => (
            <p key={conflict} className="alert error" role="alert">
              {conflict}
            </p>
          ))}
          <details className="preparation-evidence">
            <summary>
              Requisitos con evidencia ·{' '}
              {preparation.skill_score === null
                ? 'tecnologías sin precisar'
                : `${preparation.skill_score}% de tecnologías acreditadas`}
            </summary>
            <ul>
              {preparation.requirements.map((item, index) => (
                <li key={index}>
                  <strong>{item.requirement}</strong> ·{' '}
                  <span className={`requirement-${item.status}`}>{statusLabels[item.status]}</span>
                  <p>{item.reason}</p>
                  {item.evidence.map((fact) => (
                    <p className="muted" key={`${fact.source}-${fact.id}`}>
                      {fact.source === 'cv' ? 'CV' : 'Perfil'} · {fact.label} ·{' '}
                      {fact.evidence || fact.detail || 'Confirmación del usuario'}
                    </p>
                  ))}
                </li>
              ))}
            </ul>
          </details>
          {!!preparation.relevant_projects.length && (
            <details>
              <summary>Proyectos confirmados relacionados</summary>
              <ul>
                {preparation.relevant_projects.map((project) => (
                  <li key={`${project.source}-${project.id}`}>
                    {project.label} ·{' '}
                    {project.project_kind === 'academic'
                      ? 'Académico'
                      : project.project_kind === 'personal'
                        ? 'Personal'
                        : 'Origen por confirmar'}
                    <p>{project.detail}</p>
                  </li>
                ))}
              </ul>
            </details>
          )}
          <details>
            <summary>Respuestas sugeridas a preguntas frecuentes</summary>
            {preparation.answers.map((answer) => (
              <div key={answer.question}>
                <h5>{answer.question}</h5>
                <p className="cv-text">{answer.answer}</p>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void act(() => copy(answer.answer))}
                >
                  Copiar respuesta · {answer.question}
                </button>
              </div>
            ))}
          </details>
          <button
            type="button"
            className="secondary"
            disabled={busy || (editing && dirty)}
            onClick={() => {
              setSelected(null);
              setTitle(`Presentación ${drafts.length + 1}`);
              setBody(preparation.presentation);
              setEditing(true);
              setReviewed(false);
              setNotice('');
            }}
          >
            Preparar nueva presentación
          </button>
          <h5>Versiones guardadas ({drafts.length})</h5>
          <ul className="draft-list">
            {drafts.map((draft) => (
              <li key={draft.id}>
                <button
                  type="button"
                  disabled={busy || (editing && dirty)}
                  onClick={() => {
                    setSelected(draft);
                    setTitle(draft.title);
                    setBody(draft.body);
                    setEditing(true);
                    setReviewed(false);
                    setNotice('');
                  }}
                >
                  {draft.title}
                </button>{' '}
                ·{' '}
                {draft.stale
                  ? 'Evidencia desactualizada'
                  : draft.approved_at
                    ? 'Aprobado por vos'
                    : 'Pendiente de aprobación'}
              </li>
            ))}
          </ul>
          {editing && (
            <form
              aria-label="Versión de candidatura"
              onSubmit={(event) => {
                event.preventDefault();
                void act(async () => {
                  const result = selected
                    ? await api.updateDraft(applicationId, selected.id, {
                        title,
                        body,
                        expected_updated_at: selected.updated_at,
                      })
                    : await api.createDraft(applicationId, {
                        title,
                        body,
                        basis_hash: preparation.basis_hash,
                      });
                  saved(result);
                  setNotice('Versión de candidatura guardada.');
                });
              }}
            >
              <fieldset disabled={busy}>
                <label>
                  Nombre de la versión
                  <input
                    required
                    maxLength={200}
                    value={title}
                    onChange={(event) => {
                      setTitle(event.target.value);
                      setReviewed(false);
                    }}
                  />
                </label>
                <label>
                  Texto de la candidatura
                  <textarea
                    required
                    rows={9}
                    maxLength={20000}
                    value={body}
                    onChange={(event) => {
                      setBody(event.target.value);
                      setReviewed(false);
                    }}
                  />
                </label>
                {selected?.stale && (
                  <p className="alert error">
                    El perfil, CV o aviso cambió desde la creación. Prepará una nueva versión con la
                    evidencia actual.
                  </p>
                )}
                <div className="tracker-links">
                  <button className="primary" type="submit" disabled={!dirty}>
                    Guardar versión
                  </button>
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => void act(() => copy(body))}
                  >
                    Copiar texto preparado
                  </button>
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => {
                      setEditing(false);
                      setBody('');
                      setSelected(null);
                      setReviewed(false);
                    }}
                  >
                    Cerrar edición{dirty ? ' y descartar cambios' : ''}
                  </button>
                </div>
                {selected && (
                  <>
                    <label className="checkbox">
                      <input
                        type="checkbox"
                        checked={reviewed}
                        onChange={(event) => setReviewed(event.target.checked)}
                      />
                      Revisé el texto y la evidencia de esta versión
                    </label>
                    <button
                      type="button"
                      disabled={
                        !reviewed ||
                        dirty ||
                        selected.stale ||
                        preparation.conflicts.length > 0 ||
                        !!selected.approved_at
                      }
                      onClick={() =>
                        void act(async () => {
                          saved(
                            await api.updateDraft(applicationId, selected.id, {
                              approve: true,
                              expected_updated_at: selected.updated_at,
                            }),
                          );
                          setNotice('Borrador aprobado por vos.');
                        })
                      }
                    >
                      Aprobar versión guardada
                    </button>
                    {selected.approved_at && (
                      <p>
                        Aprobada {new Date(selected.approved_at).toLocaleString('es-AR')}. Una
                        edición vuelve a dejarla pendiente.
                      </p>
                    )}
                    <button
                      type="button"
                      className="text-button"
                      onClick={() =>
                        void act(async () => {
                          await api.deleteDraft(applicationId, selected.id);
                          setDrafts((current) =>
                            current.filter((draft) => draft.id !== selected.id),
                          );
                          setSelected(null);
                          setEditing(false);
                          setBody('');
                          setNotice('Versión eliminada.');
                        })
                      }
                    >
                      Eliminar esta versión
                    </button>
                  </>
                )}
              </fieldset>
            </form>
          )}
        </>
      )}
    </section>
  );
}
