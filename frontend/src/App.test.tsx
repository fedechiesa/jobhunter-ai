import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { api } from './api';
import { emptyProfessional } from './components/ProfessionalEditor';
import type { ApplicationDetail, Job, MatchScore, Profile } from './types';

vi.mock('./api', () => ({
  PAGE_SIZE: 20,
  api: {
    jobs: vi.fn(),
    profile: vi.fn(),
    createJob: vi.fn(),
    saveProfile: vi.fn(),
    match: vi.fn(),
    cv: vi.fn(),
    applications: vi.fn(),
    application: vi.fn(),
    trackJob: vi.fn(),
    updateApplication: vi.fn(),
  },
}));
vi.mock('./components/DiscoveryPanel', () => ({ DiscoveryPanel: () => null }));
vi.mock('./components/CandidateAssistant', () => ({ CandidateAssistant: () => null }));
vi.mock('./components/DailyReview', () => ({ DailyReview: () => null }));
vi.mock('./components/CVLibrary', () => ({ CVLibrary: () => null }));
vi.mock('./components/CVSelector', () => ({ CVSelector: () => null }));

const profile: Profile = {
  id: 1,
  skills: ['python'],
  experience_years: 2,
  preferred_location: '',
  prefer_remote: true,
};
const score: MatchScore = {
  id: 1,
  job_id: 1,
  candidate_id: 1,
  score: 55,
  skill_score: 50,
  experience_score: 50,
  location_score: 100,
  matched_skills: ['python'],
  missing_skills: ['sql'],
  algorithm_version: 'deterministic-v1',
  created_at: '2026-01-01T00:00:00Z',
};
const job: Job = {
  id: 1,
  title: 'Backend Engineer',
  company: 'Example Labs',
  description: 'Fictional test opening.',
  location: 'Example City',
  remote: true,
  required_skills: ['python', 'sql'],
  experience_years: 4,
  url: 'https://example.com/jobs/1',
  source_id: 1,
  created_at: '2026-01-01T00:00:00Z',
  match_score: null,
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.jobs).mockResolvedValue([]);
  vi.mocked(api.profile).mockResolvedValue(null);
  vi.mocked(api.applications).mockResolvedValue([]);
  vi.mocked(api.cv).mockResolvedValue(null);
});

describe('dashboard', () => {
  it('tracks a discovered job and preserves the legacy draft while recording a manual application', async () => {
    const user = userEvent.setup();
    const created: ApplicationDetail = {
      id: 10,
      job,
      status: 'saved',
      applied_on: null,
      next_action: '',
      next_action_on: null,
      notes: '',
      draft: 'Borrador anterior de Sprint 3B',
      updated_at: job.created_at,
      created_at: job.created_at,
      history: [
        {
          id: 1,
          previous_status: null,
          status: 'saved',
          changed_fields: [],
          created_at: job.created_at,
        },
      ],
    };
    vi.mocked(api.jobs).mockResolvedValue([job]);
    vi.mocked(api.profile).mockResolvedValue({
      ...profile,
      skills: ['python', 'sql'],
      professional: {
        ...emptyProfessional(),
        skills: [
          { name: 'python', confirmation: 'user_confirmed' },
          { name: 'sql', confirmation: 'pending' },
        ],
        languages: [
          { name: 'Inglés', level: 'basic', confirmation: 'user_confirmed' },
          { name: 'Francés', level: 'advanced', confirmation: 'pending' },
        ],
      },
    });
    vi.mocked(api.trackJob).mockResolvedValue(created);
    vi.mocked(api.application).mockResolvedValue(created);
    vi.mocked(api.updateApplication).mockRejectedValueOnce(new Error('Error temporal'));
    vi.mocked(api.updateApplication).mockImplementationOnce(async (_id, changes) => ({
      ...created,
      ...changes,
      history: [
        {
          id: 2,
          previous_status: 'saved',
          status: 'applied',
          changed_fields: ['status', 'applied_on', 'notes'],
          created_at: job.created_at,
        },
        ...created.history,
      ],
    }));

    render(<App />);
    const tracker = screen.getByRole('region', { name: 'Mis postulaciones' });
    expect(await within(tracker).findByText(/Guardá una oportunidad/)).toBeInTheDocument();
    await user.click(await screen.findByRole('button', { name: 'Guardar como candidata' }));
    expect(api.trackJob).toHaveBeenCalledWith(job.id);
    expect(
      await within(tracker).findByRole('heading', {
        name: 'Preparar candidatura · Backend Engineer',
      }),
    ).toBeInTheDocument();
    expect(within(tracker).getByRole('link', { name: /Abrir oferta original/ })).toHaveAttribute(
      'href',
      job.url,
    );
    expect(
      within(tracker).getByLabelText('Borrador de presentación', { exact: false }),
    ).toHaveValue('Borrador anterior de Sprint 3B');
    await user.selectOptions(within(tracker).getByLabelText('Estado'), 'applied');
    fireEvent.change(within(tracker).getByLabelText('Fecha de postulación'), {
      target: { value: '2026-11-04' },
    });
    await user.type(
      within(tracker).getByLabelText('Notas de candidatura'),
      'Enviada desde el portal',
    );
    await user.type(
      within(tracker).getByLabelText('Próxima acción', { exact: true }),
      'Consultar respuesta',
    );
    const save = within(tracker).getByRole('button', { name: 'Guardar candidatura' });
    await user.click(save);
    expect(await within(tracker).findByRole('alert')).toHaveTextContent('Error temporal');
    expect(within(tracker).getByLabelText('Notas de candidatura')).toHaveValue(
      'Enviada desde el portal',
    );
    await user.click(save);
    expect(
      await within(tracker).findByText('Cambios de candidatura guardados.'),
    ).toBeInTheDocument();
    expect(api.updateApplication).toHaveBeenLastCalledWith(
      10,
      expect.objectContaining({
        status: 'applied',
        applied_on: '2026-11-04',
        notes: 'Enviada desde el portal',
        next_action: 'Consultar respuesta',
        expected_updated_at: created.updated_at,
      }),
    );
    await user.click(within(tracker).getByText('Historial de cambios (2)'));
    expect(within(tracker).getByText(/Interesante → Postulada/)).toBeVisible();
    await user.click(within(tracker).getByRole('button', { name: 'Volver a mis postulaciones' }));
    expect(within(tracker).getByText('Consultar respuesta', { exact: false })).toBeVisible();
    await user.selectOptions(within(tracker).getByLabelText('Filtrar postulaciones'), 'saved');
    expect(within(tracker).getByText('No hay candidaturas en este estado.')).toBeVisible();
  });
  it('shows loading and then an empty state', async () => {
    render(<App />);
    expect(screen.getByText('Cargando oportunidades…')).toBeInTheDocument();
    expect(await screen.findByText('Un tablero lleno de posibilidades')).toBeInTheDocument();
  });

  it('shows API errors and retries', async () => {
    vi.mocked(api.jobs).mockRejectedValueOnce(new Error('No se pudo conectar con la API.'));
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo conectar');
    await userEvent.click(screen.getByRole('button', { name: 'Reintentar carga' }));
    expect(await screen.findByText('Un tablero lleno de posibilidades')).toBeInTheDocument();
  });

  it('disables matching until a profile exists', async () => {
    vi.mocked(api.jobs).mockResolvedValue([job]);
    render(<App />);
    expect(await screen.findByRole('heading', { name: job.title })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Calcular match' })).toBeDisabled();
  });

  it('calculates and displays a score and its explanation', async () => {
    vi.mocked(api.jobs).mockResolvedValue([job]);
    vi.mocked(api.profile).mockResolvedValue(profile);
    vi.mocked(api.match).mockResolvedValue(score);
    render(<App />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular match' }));
    expect(await screen.findByText('55', { exact: true })).toBeInTheDocument();
    expect(api.match).toHaveBeenCalledWith(1);
    expect(screen.getByText('Por cubrir: sql')).toBeInTheDocument();
  });

  it('keeps a failed match visible as an actionable error', async () => {
    vi.mocked(api.jobs).mockResolvedValue([job]);
    vi.mocked(api.profile).mockResolvedValue(profile);
    vi.mocked(api.match).mockRejectedValue(new Error('La base de datos no está disponible.'));
    render(<App />);
    await userEvent.click(await screen.findByRole('button', { name: 'Calcular match' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'La base de datos no está disponible.',
    );
    expect(screen.getByRole('heading', { name: job.title })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Calcular match' })).toBeEnabled();
  });

  it('saves a profile and invalidates displayed scores', async () => {
    vi.mocked(api.jobs).mockResolvedValue([{ ...job, match_score: score }]);
    vi.mocked(api.profile).mockResolvedValue(profile);
    vi.mocked(api.saveProfile).mockResolvedValue({ ...profile, skills: ['python', 'sql'] });
    render(<App />);
    await screen.findByText('55', { exact: true });
    vi.mocked(api.jobs).mockResolvedValue([job]);
    await userEvent.click(screen.getByRole('button', { name: 'Mi perfil' }));
    const input = screen.getByLabelText('Habilidades, separadas por comas');
    await userEvent.clear(input);
    await userEvent.type(input, 'python, sql');
    await userEvent.click(screen.getByRole('button', { name: 'Guardar perfil' }));
    expect(await screen.findByText('Sin evaluar')).toBeInTheDocument();
    expect(api.saveProfile).toHaveBeenCalledWith({
      skills: ['python', 'sql'],
      experience_years: 2,
      preferred_location: '',
      prefer_remote: true,
    });
  });

  it('creates a manual job from the form', async () => {
    vi.mocked(api.createJob).mockImplementation(async () => {
      vi.mocked(api.jobs).mockResolvedValue([job]);
      return job;
    });
    render(<App />);
    await screen.findByText('Un tablero lleno de posibilidades');
    await userEvent.click(screen.getByRole('button', { name: '+ Agregar oferta' }));
    await userEvent.type(screen.getByLabelText('Puesto'), job.title);
    await userEvent.type(screen.getByLabelText('Empresa'), job.company);
    await userEvent.type(screen.getByLabelText('Descripción'), job.description);
    await userEvent.click(screen.getByRole('button', { name: 'Guardar oferta' }));
    expect(await screen.findByRole('heading', { name: job.title })).toBeInTheDocument();
    expect(api.createJob).toHaveBeenCalledWith(
      expect.objectContaining({ title: job.title, company: job.company, url: null }),
    );
  });

  it('paginates using the API instead of silently truncating results', async () => {
    vi.mocked(api.jobs).mockResolvedValue(
      Array.from({ length: 20 }, (_, index) => ({ ...job, id: index + 1 })),
    );
    render(<App />);
    await screen.findAllByRole('heading', { name: job.title });
    vi.mocked(api.jobs).mockResolvedValue([]);
    await userEvent.click(
      within(screen.getByRole('navigation')).getByRole('button', { name: 'Siguiente →' }),
    );
    expect(await screen.findByText('Llegaste al final')).toBeInTheDocument();
    await waitFor(() =>
      expect(api.jobs).toHaveBeenLastCalledWith(1, { sort: 'recommended', availability: 'active' }),
    );
    expect(screen.getByRole('button', { name: 'Siguiente →' })).toBeDisabled();
  });

  it('shows pending state during matching', async () => {
    vi.mocked(api.jobs).mockResolvedValue([job]);
    vi.mocked(api.profile).mockResolvedValue(profile);
    vi.mocked(api.match).mockReturnValue(new Promise(() => {}));
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: 'Calcular match' }));
    expect(screen.getByRole('button', { name: 'Calculando…' })).toBeDisabled();
  });
});
