import { useEffect, useState } from 'react';
import { api } from '../api';
import type { MasterCV, Profile } from '../types';
import { CVManager } from './CVManager';

export function CVLibrary({
  profile,
  onChanged,
}: {
  profile: Profile | null;
  onChanged: () => void;
}) {
  const [documents, setDocuments] = useState<MasterCV[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [version, setVersion] = useState(0);
  const [label, setLabel] = useState('CV español');
  const [language, setLanguage] = useState('es');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api.cvDocuments().then(
      (items) => {
        if (active) {
          setDocuments(items);
          setSelected((current) =>
            items.some((cv) => cv.id === current) ? current : (items[0]?.id ?? null),
          );
        }
      },
      (reason) => {
        if (active) setError(reason.message);
      },
    );
    return () => {
      active = false;
    };
  }, [version]);
  async function add() {
    if (!file) return;
    setBusy(true);
    setError('');
    try {
      const params = new URLSearchParams({ append: 'true', label, language });
      const cv = await api.importCV(file, null, `?${params}`);
      setSelected(cv.id ?? null);
      setFile(null);
      setVersion((value) => value + 1);
      onChanged();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'No se pudo importar el CV.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="cv-library">
      <h2>Biblioteca privada de CV</h2>
      <p>Conservá versiones en español e inglés y elegí un documento por candidatura.</p>
      {error && (
        <p role="alert" className="alert error">
          {error}
        </p>
      )}
      <label>
        Documento para revisar
        <select
          value={selected ?? ''}
          onChange={(event) => setSelected(Number(event.target.value))}
        >
          {!documents.length && <option value="">Todavía no hay CV importados</option>}
          {documents.map((cv) => (
            <option key={cv.id} value={cv.id}>
              {cv.label} · {cv.language}
            </option>
          ))}
        </select>
      </label>
      <details>
        <summary>Agregar otro CV sin reemplazar los existentes</summary>
        <fieldset disabled={busy}>
          <label>
            Nombre del documento
            <input
              maxLength={100}
              value={label}
              onChange={(event) => setLabel(event.target.value)}
            />
          </label>
          <label>
            Idioma
            <select value={language} onChange={(event) => setLanguage(event.target.value)}>
              <option value="es">Español</option>
              <option value="en">Inglés</option>
            </select>
          </label>
          <label>
            Nuevo PDF privado
            <input
              type="file"
              accept="application/pdf"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
          </label>
          <button type="button" disabled={!file || !label.trim()} onClick={() => void add()}>
            {busy ? 'Importando…' : 'Agregar CV a la biblioteca'}
          </button>
        </fieldset>
      </details>
      {selected && (
        <CVManager
          key={selected}
          documentId={selected}
          profile={profile}
          onChanged={() => {
            setVersion((value) => value + 1);
            onChanged();
          }}
        />
      )}
    </section>
  );
}
