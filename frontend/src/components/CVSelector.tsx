import { useEffect, useState } from 'react';
import { api } from '../api';
import type { ApplicationDetail, MasterCV } from '../types';

export function CVSelector({
  application,
  onSaved,
}: {
  application: ApplicationDetail;
  onSaved: (item: ApplicationDetail) => void;
}) {
  const [documents, setDocuments] = useState<MasterCV[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    api.cvDocuments().then(
      (items) => {
        if (active) setDocuments(items);
      },
      (reason) => {
        if (active) setError(reason.message);
      },
    );
    return () => {
      active = false;
    };
  }, []);
  async function choose(value: string) {
    setBusy(true);
    setError('');
    try {
      onSaved(
        await api.updateApplication(application.id, {
          cv_id: value ? Number(value) : null,
          expected_updated_at: application.updated_at,
        }),
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo seleccionar el CV.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="cv-selection">
      <label>
        CV para esta candidatura
        <select
          disabled={busy}
          value={application.cv_id ?? ''}
          onChange={(event) => void choose(event.target.value)}
        >
          <option value="">CV principal predeterminado</option>
          {documents.map((cv) => (
            <option key={cv.id} value={cv.id}>
              {cv.label} · {cv.language}
            </option>
          ))}
        </select>
      </label>
      <p className="muted">
        Cambiar el CV requiere revisar y aprobar nuevamente los borradores anteriores.
      </p>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}
