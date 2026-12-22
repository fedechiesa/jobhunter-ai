import { useEffect, useState } from 'react';
import { api } from '../api';
import type { CVFact, CVFactKind, MasterCV, Profile } from '../types';

const kinds: Record<CVFactKind, string> = {
  name: 'Nombre',
  skill: 'Competencia',
  education: 'Estudio',
  project: 'Proyecto',
  work: 'Experiencia laboral',
  language: 'Idioma',
};
const levels = {
  unknown: 'Por confirmar',
  basic: 'Básico',
  intermediate: 'Intermedio',
  advanced: 'Avanzado',
  fluent: 'Fluido',
  native: 'Nativo',
};

export function CVManager({
  profile,
  onChanged,
  documentId,
}: {
  profile: Profile | null;
  onChanged: () => void;
  documentId?: number;
}) {
  const [cv, setCV] = useState<MasterCV | null>(null);
  const [facts, setFacts] = useState<CVFact[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [deleting, setDeleting] = useState(false);
  const [newKind, setNewKind] = useState<CVFactKind>('skill');
  const confirmedProfile = [
    ...(profile?.professional?.skills ?? [])
      .filter((item) => item.confirmation === 'user_confirmed')
      .map((item) => `Competencia · ${item.name} · ${item.details ?? ''}`),
    ...(profile?.professional?.education ?? [])
      .filter((item) => item.confirmation === 'user_confirmed')
      .map((item) => `Estudio · ${item.title} · ${item.institution}`),
    ...(profile?.professional?.projects ?? [])
      .filter((item) => item.confirmation === 'user_confirmed')
      .map((item) => `Proyecto · ${item.name} · ${item.description}`),
    ...(profile?.professional?.work_experience ?? [])
      .filter((item) => item.confirmation === 'user_confirmed')
      .map((item) => `Trabajo · ${item.role} · ${item.details}`),
    ...(profile?.professional?.languages ?? [])
      .filter((item) => item.confirmation === 'user_confirmed')
      .map((item) => `Idioma · ${item.name} · ${levels[item.level]}`),
  ];
  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .cv(documentId)
      .then((result) => {
        if (active) {
          setCV(result);
          setFacts(result?.facts ?? []);
        }
      })
      .catch((reason: Error) => {
        if (active) setError(reason.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [attempt, documentId]);

  async function act(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await action();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo actualizar el CV.');
    } finally {
      setBusy(false);
    }
  }
  function update(index: number, change: Partial<CVFact>) {
    setFacts((current) => current.map((fact, i) => (i === index ? { ...fact, ...change } : fact)));
    setNotice('');
  }
  function useSaved(result: MasterCV) {
    setCV(result);
    setFacts(result.facts);
    setDeleting(false);
    onChanged();
  }

  return (
    <section className="editor cv-manager" aria-labelledby="cv-title">
      <h2 id="cv-title">CV maestro privado</h2>
      <p>
        Importá tu PDF y revisá los datos que utilizará el asistente. Las confirmaciones se guardan
        al pulsar Guardar revisión del CV.
      </p>
      {loading && <p role="status">Cargando CV maestro…</p>}
      {error && (
        <div role="alert" className="alert error">
          <p>{error}</p>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setError('');
              setAttempt((value) => value + 1);
            }}
          >
            Recargar CV guardado
          </button>
        </div>
      )}
      {notice && (
        <p role="status" className="alert success">
          {notice}
        </p>
      )}
      <fieldset disabled={busy || loading}>
        <label>
          CV en PDF (máximo 5 MiB)
          <input
            key={cv?.revision ?? 'new-cv'}
            type="file"
            accept="application/pdf,.pdf"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>
        {cv && (
          <p className="muted">
            Reemplazar el CV elimina sus confirmaciones y las versiones de borradores asociadas.
            Revisá el nuevo archivo antes de confirmar sus datos.
          </p>
        )}
        <button
          type="button"
          className="secondary"
          disabled={!file}
          onClick={() =>
            void act(async () => {
              if (!file) return;
              if (file.size > 5 * 1024 * 1024 || (file.type && file.type !== 'application/pdf'))
                throw new Error('Seleccioná un PDF de hasta 5 MiB.');
              useSaved(
                await (documentId
                  ? api.importCV(file, cv?.revision ?? null, `?document_id=${documentId}`)
                  : api.importCV(file, cv?.revision ?? null)),
              );
              setFile(null);
              setNotice('PDF importado. Revisá y confirmá los datos extraídos.');
            })
          }
        >
          {busy ? 'Procesando…' : cv ? 'Reemplazar CV' : 'Importar PDF'}
        </button>
      </fieldset>
      {cv && (
        <>
          <p className="muted">
            Procedencia · PDF local. Importado {new Date(cv.imported_at).toLocaleString('es-AR')}.
            Revisión actualizada {new Date(cv.updated_at).toLocaleString('es-AR')}.
          </p>
          {cv.warnings.map((warning) => (
            <p className="muted" key={warning}>
              {warning}
            </p>
          ))}
          <details>
            <summary>Vista previa del texto extraído</summary>
            <pre className="cv-text">{cv.text}</pre>
          </details>
          <details>
            <summary>Comparar con el perfil confirmado</summary>
            {profile && (
              <p>
                Experiencia IT remunerada declarada en Mi perfil · {profile.experience_years} años.
              </p>
            )}
            <ul>
              {confirmedProfile.map((entry, index) => (
                <li key={index}>{entry}</li>
              ))}
            </ul>
            {!confirmedProfile.length && (
              <p>Completá las confirmaciones de Mi perfil para comparar sus datos.</p>
            )}
            <p>Los cambios de estos datos se guardan desde el formulario de Mi perfil.</p>
          </details>
          <form
            aria-label="Revisión del CV"
            onSubmit={(event) => {
              event.preventDefault();
              void act(async () => {
                useSaved(await api.reviewCV(cv, facts));
                setNotice('Revisión del CV guardada. Ya podés preparar una candidatura.');
              });
            }}
          >
            <fieldset disabled={busy || loading}>
              <p>
                Datos confirmados en esta revisión · {facts.filter((fact) => fact.confirmed).length}{' '}
                de {facts.length}
              </p>
              {facts.map((fact, index) => {
                const existing =
                  fact.kind === 'skill'
                    ? profile?.professional?.skills.find(
                        (skill) => skill.name.toLowerCase() === fact.label.toLowerCase(),
                      )
                    : null;
                return (
                  <fieldset key={fact.id} className="cv-fact">
                    <legend>
                      {kinds[fact.kind]} {index + 1}
                    </legend>
                    <label>
                      Dato
                      <input
                        required
                        maxLength={200}
                        value={fact.label}
                        onChange={(event) => update(index, { label: event.target.value })}
                      />
                    </label>
                    {existing && (
                      <p className="muted">
                        Perfil existente ·{' '}
                        {existing.confirmation === 'user_confirmed'
                          ? 'competencia confirmada'
                          : 'competencia pendiente'}
                        {existing.details ? ` · ${existing.details}` : ''}
                      </p>
                    )}
                    <label className="checkbox">
                      <input
                        type="checkbox"
                        checked={fact.confirmed}
                        onChange={(event) => update(index, { confirmed: event.target.checked })}
                      />
                      Confirmo este dato para usarlo
                    </label>
                    <details>
                      <summary>Editar contexto y revisar evidencia</summary>
                      <p>
                        Texto de origen · {fact.evidence || 'Agregado durante la revisión manual'}
                      </p>
                      <label>
                        Tipo de dato
                        <select
                          value={fact.kind}
                          onChange={(event) =>
                            update(index, { kind: event.target.value as CVFactKind })
                          }
                        >
                          {Object.entries(kinds).map(([kind, label]) => (
                            <option key={kind} value={kind}>
                              {label}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Contexto confirmado
                        <textarea
                          maxLength={2000}
                          rows={2}
                          value={fact.detail}
                          onChange={(event) => update(index, { detail: event.target.value })}
                        />
                      </label>
                      {fact.kind === 'project' && (
                        <>
                          <label>
                            Origen del proyecto
                            <select
                              value={fact.project_kind}
                              onChange={(event) =>
                                update(index, {
                                  project_kind: event.target.value as CVFact['project_kind'],
                                })
                              }
                            >
                              <option value="unknown">Por confirmar</option>
                              <option value="academic">Académico</option>
                              <option value="personal">Personal</option>
                            </select>
                          </label>
                          <label>
                            Tecnologías del proyecto
                            <input
                              maxLength={8000}
                              value={fact.technologies.join(', ')}
                              onChange={(event) =>
                                update(index, {
                                  technologies: event.target.value
                                    .split(',')
                                    .map((value) => value.trim())
                                    .filter(Boolean),
                                })
                              }
                            />
                          </label>
                        </>
                      )}
                      {fact.kind === 'work' && (
                        <label>
                          Remuneración del trabajo
                          <select
                            value={fact.paid === null ? 'unknown' : String(fact.paid)}
                            onChange={(event) =>
                              update(index, {
                                paid:
                                  event.target.value === 'unknown'
                                    ? null
                                    : event.target.value === 'true',
                              })
                            }
                          >
                            <option value="unknown">Por confirmar</option>
                            <option value="true">Remunerado</option>
                            <option value="false">No remunerado</option>
                          </select>
                        </label>
                      )}
                      {fact.kind === 'language' && (
                        <label>
                          Nivel de idioma
                          <select
                            value={fact.level}
                            onChange={(event) =>
                              update(index, { level: event.target.value as CVFact['level'] })
                            }
                          >
                            {Object.entries(levels).map(([level, label]) => (
                              <option key={level} value={level}>
                                {label}
                              </option>
                            ))}
                          </select>
                        </label>
                      )}
                      <button
                        type="button"
                        onClick={() =>
                          setFacts((current) => current.filter((item) => item.id !== fact.id))
                        }
                      >
                        Quitar dato de la revisión
                      </button>
                    </details>
                  </fieldset>
                );
              })}
              <div className="tracker-links">
                <label>
                  Tipo de nuevo dato
                  <select
                    value={newKind}
                    onChange={(event) => setNewKind(event.target.value as CVFactKind)}
                  >
                    {Object.entries(kinds).map(([kind, label]) => (
                      <option key={kind} value={kind}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  disabled={facts.length >= 200}
                  onClick={() =>
                    setFacts((current) => [
                      ...current,
                      {
                        id: crypto.randomUUID(),
                        kind: newKind,
                        label: '',
                        detail: '',
                        confirmed: false,
                        technologies: [],
                        project_kind: 'unknown',
                        paid: null,
                        level: 'unknown',
                        evidence: '',
                        origin: 'user_review',
                      },
                    ])
                  }
                >
                  Agregar dato manual
                </button>
              </div>
              <button className="primary" type="submit">
                Guardar revisión del CV
              </button>
            </fieldset>
          </form>
          <div className="cv-delete">
            {deleting ? (
              <>
                <p>
                  Se eliminarán el PDF, su texto, las confirmaciones y los borradores asociados al
                  CV.
                </p>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    void act(async () => {
                      if (documentId) await api.deleteCV(cv.revision, documentId);
                      else await api.deleteCV(cv.revision);
                      setCV(null);
                      setFacts([]);
                      setDeleting(false);
                      onChanged();
                      setNotice('CV y datos derivados eliminados.');
                    })
                  }
                >
                  Confirmar eliminación del CV
                </button>
                <button type="button" disabled={busy} onClick={() => setDeleting(false)}>
                  Cancelar
                </button>
              </>
            ) : (
              <button type="button" disabled={busy} onClick={() => setDeleting(true)}>
                Eliminar CV y datos derivados
              </button>
            )}
          </div>
        </>
      )}
    </section>
  );
}
