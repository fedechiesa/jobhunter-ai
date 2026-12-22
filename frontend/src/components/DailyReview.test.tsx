import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../api';
import { DailyReview } from './DailyReview';

vi.mock('../api', () => ({
  api: {
    dashboard: vi.fn(),
    operationSettings: vi.fn(),
    syncHistory: vi.fn(),
    saveOperationSettings: vi.fn(),
    markReviewed: vi.fn(),
  },
}));
const summary = {
  active_jobs: 700,
  new_since_review: 12,
  compatible_jobs: 8,
  pending_applications: 3,
  last_reviewed_at: null,
  sources: [],
  best_new: [],
};
const controls = { auto_sync: true, interval_seconds: 3600, last_reviewed_at: null };
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.dashboard).mockResolvedValue(summary);
  vi.mocked(api.operationSettings).mockResolvedValue(controls);
  vi.mocked(api.syncHistory).mockResolvedValue([]);
  vi.mocked(api.saveOperationSettings).mockResolvedValue(controls);
  vi.mocked(api.markReviewed).mockResolvedValue(controls);
});
it('shows global counts and explicitly marks the review boundary', async () => {
  const user = userEvent.setup();
  const best = vi.fn();
  render(<DailyReview version={0} onBest={best} />);
  expect(await screen.findByText(/700 ofertas activas/)).toBeVisible();
  expect(screen.getByText('12')).toBeVisible();
  await user.click(screen.getByRole('button', { name: 'Ver mejores ofertas nuevas' }));
  expect(best).toHaveBeenCalledWith(null);
  await user.click(screen.getByRole('button', { name: /Marcar oportunidades/ }));
  expect(api.markReviewed).toHaveBeenCalledOnce();
  await user.click(screen.getByText('Sincronización automática e historial'));
  await user.clear(screen.getByLabelText('Intervalo en minutos'));
  await user.type(screen.getByLabelText('Intervalo en minutos'), '30');
  await user.click(screen.getByRole('button', { name: 'Guardar automatización' }));
  expect(api.saveOperationSettings).toHaveBeenCalledWith(
    expect.objectContaining({ interval_seconds: 1800 }),
  );
});
it('shows a retry when the operational API is unavailable', async () => {
  vi.mocked(api.dashboard).mockRejectedValueOnce(new Error('Servicio no disponible'));
  render(<DailyReview version={0} onBest={vi.fn()} />);
  const alert = await screen.findByRole('alert');
  expect(alert).toHaveTextContent('Servicio no disponible');
  await userEvent.click(within(alert).getByRole('button', { name: 'Reintentar resumen' }));
  await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
});
