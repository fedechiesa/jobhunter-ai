import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../api';
import type { MasterCV } from '../types';
import { CVManager } from './CVManager';

vi.mock('../api', () => ({
  api: { cv: vi.fn(), importCV: vi.fn(), reviewCV: vi.fn(), deleteCV: vi.fn() },
}));
const cv: MasterCV = {
  revision: '00000000-0000-0000-0000-000000000001',
  imported_at: '2026-11-25T12:00:00Z',
  updated_at: '2026-11-25T12:00:00Z',
  text: 'CV ficticio para pruebas. Python y un proyecto académico.',
  warnings: ['Revisá los datos extraídos.'],
  facts: [
    {
      id: 'skill-1',
      kind: 'skill',
      label: 'python',
      detail: '',
      confirmed: false,
      technologies: [],
      project_kind: 'unknown',
      paid: null,
      level: 'unknown',
      evidence: 'Python',
      origin: 'pdf_text',
    },
  ],
};
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.cv).mockResolvedValue(null);
});

it('imports a PDF, previews pending facts and saves only explicit confirmations', async () => {
  const user = userEvent.setup();
  const changed = vi.fn();
  vi.mocked(api.importCV).mockResolvedValue(cv);
  vi.mocked(api.reviewCV).mockResolvedValue({
    ...cv,
    facts: cv.facts.map((fact) => ({ ...fact, confirmed: true })),
  });
  render(<CVManager profile={null} onChanged={changed} />);
  await screen.findByRole('button', { name: 'Importar PDF' });
  const file = new File(['%PDF-fixture'], 'fictional.pdf', { type: 'application/pdf' });
  await user.upload(screen.getByLabelText('CV en PDF (máximo 5 MiB)'), file);
  await user.click(screen.getByRole('button', { name: 'Importar PDF' }));
  expect(api.importCV).toHaveBeenCalledWith(file, null);
  const group = await screen.findByRole('group', { name: 'Competencia 1' });
  expect(within(group).getByRole('checkbox')).not.toBeChecked();
  await user.click(within(group).getByRole('checkbox'));
  await user.click(screen.getByRole('button', { name: 'Guardar revisión del CV' }));
  expect(api.reviewCV).toHaveBeenCalledWith(cv, [
    expect.objectContaining({ label: 'python', confirmed: true }),
  ]);
  expect(await screen.findByText(/Revisión del CV guardada/)).toBeVisible();
  expect(changed).toHaveBeenCalledTimes(2);
});

it('preserves the current CV on import failure and explicitly deletes its derived data', async () => {
  const user = userEvent.setup();
  vi.mocked(api.cv).mockResolvedValue(cv);
  vi.mocked(api.importCV).mockRejectedValue(new Error('PDF sin texto confiable'));
  vi.mocked(api.deleteCV).mockResolvedValue({ deleted: true });
  render(<CVManager profile={null} onChanged={vi.fn()} />);
  await screen.findByRole('group', { name: 'Competencia 1' });
  await user.upload(
    screen.getByLabelText('CV en PDF (máximo 5 MiB)'),
    new File(['%PDF-bad'], 'bad.pdf', { type: 'application/pdf' }),
  );
  await user.click(screen.getByRole('button', { name: 'Reemplazar CV' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('PDF sin texto confiable');
  expect(screen.getByRole('group', { name: 'Competencia 1' })).toBeVisible();
  await user.click(screen.getByRole('button', { name: 'Eliminar CV y datos derivados' }));
  expect(api.deleteCV).not.toHaveBeenCalled();
  await user.click(screen.getByRole('button', { name: 'Confirmar eliminación del CV' }));
  expect(api.deleteCV).toHaveBeenCalledWith(cv.revision);
  expect(await screen.findByText('CV y datos derivados eliminados.')).toBeVisible();
  expect(screen.queryByRole('group', { name: 'Competencia 1' })).not.toBeInTheDocument();
});
