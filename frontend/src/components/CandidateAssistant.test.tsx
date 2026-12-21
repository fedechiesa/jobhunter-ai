import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../api';
import type { ApplicationDraft, Preparation } from '../types';
import { CandidateAssistant } from './CandidateAssistant';

vi.mock('../api', () => ({
  api: {
    preparation: vi.fn(),
    drafts: vi.fn(),
    createDraft: vi.fn(),
    updateDraft: vi.fn(),
    deleteDraft: vi.fn(),
  },
}));
const preparation: Preparation = {
  algorithm: 'confirmed-templates-v1',
  basis_hash: 'a'.repeat(64),
  cv_revision: null,
  requirements: [
    { requirement: 'python', status: 'accredited', reason: 'Competencia confirmada', evidence: [] },
    { requirement: 'sql', status: 'partial', reason: 'Proyecto confirmado', evidence: [] },
  ],
  conflicts: [],
  relevant_projects: [],
  skill_score: 50,
  presentation: 'Me interesa el puesto. Mi competencia confirmada es Python.',
  answers: [{ question: '¿Qué competencias relacionadas podés aportar?', answer: 'Python' }],
  suggested_body: 'Presentacion y preguntas ficticias',
};
const draft: ApplicationDraft = {
  id: 1,
  application_id: 2,
  title: 'Presentación 1',
  body: preparation.presentation,
  approved_at: null,
  created_at: '2026-11-25T12:00:00Z',
  updated_at: '2026-11-25T12:00:00Z',
  stale: false,
  cv_revision: null,
};
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.preparation).mockResolvedValue(preparation);
  vi.mocked(api.drafts).mockResolvedValue([]);
});

it('creates, edits, approves and copies a version with confirmed template content', async () => {
  const user = userEvent.setup();
  const writeText = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue();
  vi.mocked(api.createDraft).mockResolvedValue(draft);
  vi.mocked(api.updateDraft).mockResolvedValue({
    ...draft,
    approved_at: '2026-11-25T12:05:00Z',
    updated_at: '2026-11-25T12:05:00Z',
  });
  render(<CandidateAssistant applicationId={2} version={0} />);
  await user.click(await screen.findByRole('button', { name: 'Preparar nueva presentación' }));
  expect(screen.getByLabelText('Texto de la candidatura')).toHaveValue(preparation.presentation);
  await user.click(screen.getByRole('button', { name: 'Guardar versión' }));
  expect(api.createDraft).toHaveBeenCalledWith(2, {
    title: 'Presentación 1',
    body: preparation.presentation,
    basis_hash: preparation.basis_hash,
  });
  const approve = await screen.findByRole('button', { name: 'Aprobar versión guardada' });
  expect(approve).toBeDisabled();
  await user.click(
    screen.getByRole('checkbox', { name: 'Revisé el texto y la evidencia de esta versión' }),
  );
  await user.click(approve);
  expect(await screen.findByText('Borrador aprobado por vos.')).toBeVisible();
  await user.click(screen.getByRole('button', { name: 'Copiar texto preparado' }));
  expect(writeText).toHaveBeenCalledWith(preparation.presentation);
  await user.type(screen.getByLabelText('Texto de la candidatura'), ' Texto revisado.');
  expect(screen.getByRole('checkbox')).not.toBeChecked();
  expect(screen.getByRole('button', { name: 'Aprobar versión guardada' })).toBeDisabled();
});

it('keeps edited text on a version conflict and exposes stale evidence', async () => {
  const user = userEvent.setup();
  vi.mocked(api.drafts).mockResolvedValue([{ ...draft, stale: true }]);
  vi.mocked(api.updateDraft).mockRejectedValue(new Error('El borrador cambió'));
  render(<CandidateAssistant applicationId={2} version={0} />);
  await user.click(await screen.findByRole('button', { name: 'Presentación 1' }));
  await user.clear(screen.getByLabelText('Texto de la candidatura'));
  await user.type(screen.getByLabelText('Texto de la candidatura'), 'Edición local para conservar');
  await user.click(screen.getByRole('button', { name: 'Guardar versión' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('El borrador cambió');
  expect(screen.getByLabelText('Texto de la candidatura')).toHaveValue(
    'Edición local para conservar',
  );
  expect(screen.getByRole('button', { name: 'Aprobar versión guardada' })).toBeDisabled();
});

it('shows requirement evidence and conflicting confirmations without asserting a language level', async () => {
  const user = userEvent.setup();
  vi.mocked(api.preparation).mockResolvedValue({
    ...preparation,
    conflicts: ['Niveles de inglés contradictorios'],
  });
  render(<CandidateAssistant applicationId={2} version={0} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Niveles de inglés contradictorios');
  await user.click(screen.getByText(/Requisitos con evidencia/));
  expect(
    within(screen.getByRole('region', { name: 'Asistente de candidatura' })).getByText(
      'Parcialmente cubierto',
    ),
  ).toBeVisible();
});
