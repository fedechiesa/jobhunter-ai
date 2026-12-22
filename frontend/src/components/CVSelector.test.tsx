import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../api';
import type { ApplicationDetail } from '../types';
import { CVSelector } from './CVSelector';

vi.mock('../api', () => ({ api: { cvDocuments: vi.fn(), updateApplication: vi.fn() } }));
const application = {
  id: 12,
  cv_id: null,
  updated_at: '2026-01-01T00:00:00Z',
} as ApplicationDetail;
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.cvDocuments).mockResolvedValue([
    { id: 1, label: 'Español', language: 'es' },
    { id: 2, label: 'English', language: 'en' },
  ] as Awaited<ReturnType<typeof api.cvDocuments>>);
});
it('selects the English document with concurrency protection and refreshes preparation', async () => {
  const saved = { ...application, cv_id: 2 };
  const onSaved = vi.fn();
  vi.mocked(api.updateApplication).mockResolvedValue(saved);
  render(<CVSelector application={application} onSaved={onSaved} />);
  await screen.findByRole('option', { name: 'English · en' });
  await userEvent.selectOptions(screen.getByLabelText('CV para esta candidatura'), '2');
  expect(api.updateApplication).toHaveBeenCalledWith(12, {
    cv_id: 2,
    expected_updated_at: application.updated_at,
  });
  expect(onSaved).toHaveBeenCalledWith(saved);
});
it('preserves the selected CV when another tab changed the application', async () => {
  vi.mocked(api.updateApplication).mockRejectedValue(new Error('La candidatura cambió'));
  const onSaved = vi.fn();
  render(<CVSelector application={application} onSaved={onSaved} />);
  await screen.findByRole('option', { name: 'English · en' });
  await userEvent.selectOptions(screen.getByLabelText('CV para esta candidatura'), '2');
  expect(await screen.findByRole('alert')).toHaveTextContent('La candidatura cambió');
  expect(onSaved).not.toHaveBeenCalled();
});
