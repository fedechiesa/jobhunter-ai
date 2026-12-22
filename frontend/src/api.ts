import type {
  ApplicationDetail,
  ApplicationFields,
  ApplicationSummary,
  ApplicationDraft,
  CVFact,
  MasterCV,
  Preparation,
  Job,
  JobFilters,
  JobInput,
  MatchScore,
  Profile,
  ProfileInput,
  SearchPreferences,
  Source,
  SyncRun,
  SyncStatus,
  DailyDashboard,
  OperationPreferences,
} from './types';

// Production is served by FastAPI on the same origin. A development .env must
// never redirect a production build to another project's local API.
const BASE = (
  import.meta.env.DEV
    ? (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000')
    : window.location.origin
).replace(/\/$/, '');
export const PAGE_SIZE = 20;

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, options?: RequestInit, timeoutMs = 10_000): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const destination = new URL(BASE);
    if (
      !['127.0.0.1', 'localhost', '[::1]'].includes(destination.hostname) ||
      !['http:', 'https:'].includes(destination.protocol)
    ) {
      throw new ApiError(
        403,
        'JobHunter requiere una API local de loopback para proteger tus datos.',
      );
    }
    const response = await fetch(`${BASE}${path}`, {
      ...options,
      headers: options?.body
        ? { 'Content-Type': 'application/json', ...options.headers }
        : options?.headers,
      signal: controller.signal,
    });
    if (!response.ok) {
      const messages: Record<number, string> = {
        404: 'No se encontró el registro solicitado.',
        409:
          path === '/sync' || path === '/operations/sync'
            ? 'Ya hay una sincronización en curso. Esperá a que termine.'
            : path.startsWith('/applications/')
              ? 'La candidatura fue editada desde otra pestaña. Copiá tus cambios y volvé a abrirla para revisar la versión guardada.'
              : 'Guardá tu perfil antes de calcular compatibilidad.',
        422: 'Revisá los campos: hay valores inválidos o demasiado largos.',
        503: 'La base de datos no está disponible. Revisá PostgreSQL e intentá de nuevo.',
      };
      let message = messages[response.status] ?? 'No se pudo completar la operación.';
      if (path.startsWith('/cv') || path.includes('/drafts') || path.endsWith('/preparation')) {
        const error = await response.json().catch(() => null);
        if (typeof error?.detail === 'string') message = error.detail;
      }
      throw new ApiError(response.status, message);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new Error('No se pudo conectar con la API. Revisá que el backend esté iniciado.');
  } finally {
    clearTimeout(timeout);
  }
}

export const api = {
  jobs: (page = 0, filters: JobFilters = {}) => {
    const params = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String(page * PAGE_SIZE),
    });
    Object.entries(filters).forEach(([key, value]) => {
      if (value) params.set(key, value);
    });
    return request<Job[]>(`/jobs?${params}`);
  },
  createJob: (data: JobInput) =>
    request<Job>('/jobs', { method: 'POST', body: JSON.stringify(data) }),
  profile: async () => {
    try {
      return await request<Profile>('/profile');
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) return null;
      throw error;
    }
  },
  saveProfile: (data: ProfileInput) =>
    request<Profile>('/profile', { method: 'PUT', body: JSON.stringify(data) }),
  profileDraft: () => request<ProfileInput>('/profile/draft'),
  match: (id: number) => request<MatchScore>(`/jobs/${id}/match`, { method: 'POST' }),
  applications: () => request<ApplicationSummary[]>('/applications'),
  cv: (documentId?: number) =>
    request<MasterCV | null>(documentId ? `/cv?document_id=${documentId}` : '/cv'),
  cvDocuments: () => request<MasterCV[]>('/cv/documents'),
  importCV: (file: File, revision: string | null, query = '') =>
    request<MasterCV>(
      `/cv${query}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/pdf', 'If-Match': revision ?? 'none' },
        body: file,
      },
      25000,
    ),
  reviewCV: (cv: MasterCV, facts: CVFact[]) =>
    request<MasterCV>(cv.id ? `/cv/review?document_id=${cv.id}` : '/cv/review', {
      method: 'PUT',
      body: JSON.stringify({
        revision: cv.revision,
        expected_updated_at: cv.updated_at,
        facts: facts.map(({ evidence: _evidence, origin: _origin, ...fact }) => fact),
      }),
    }),
  deleteCV: (revision: string, documentId?: number) =>
    request<{ deleted: boolean }>(documentId ? `/cv?document_id=${documentId}` : '/cv', {
      method: 'DELETE',
      headers: { 'If-Match': revision },
    }),
  dashboard: () => request<DailyDashboard>('/operations/dashboard'),
  operationSettings: () => request<OperationPreferences>('/operations/settings'),
  saveOperationSettings: (data: Pick<OperationPreferences, 'auto_sync' | 'interval_seconds'>) =>
    request<OperationPreferences>('/operations/settings', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  syncHistory: () => request<SyncRun[]>('/operations/history'),
  markReviewed: () => request<OperationPreferences>('/operations/review', { method: 'POST' }),
  startSync: () => request<{ accepted: boolean }>('/operations/sync', { method: 'POST' }),
  preparation: (id: number) => request<Preparation>(`/applications/${id}/preparation`),
  drafts: (id: number) => request<ApplicationDraft[]>(`/applications/${id}/drafts`),
  createDraft: (id: number, data: { title: string; body: string; basis_hash: string }) =>
    request<ApplicationDraft>(`/applications/${id}/drafts`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateDraft: (
    id: number,
    draftId: number,
    data: { title?: string; body?: string; approve?: boolean; expected_updated_at: string },
  ) =>
    request<ApplicationDraft>(`/applications/${id}/drafts/${draftId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
  deleteDraft: (id: number, draftId: number) =>
    request<{ deleted: boolean }>(`/applications/${id}/drafts/${draftId}`, { method: 'DELETE' }),
  application: (id: number) => request<ApplicationDetail>(`/applications/${id}`),
  trackJob: (jobId: number) =>
    request<ApplicationSummary>('/applications', {
      method: 'POST',
      body: JSON.stringify({ job_id: jobId }),
    }),
  updateApplication: (
    id: number,
    data: Partial<ApplicationFields> & { expected_updated_at?: string },
  ) =>
    request<ApplicationDetail>(`/applications/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
  sources: () => request<Source[]>('/sources'),
  updateSource: (id: number, enabled: boolean) =>
    request<Source>(`/sources/${id}`, { method: 'PATCH', body: JSON.stringify({ enabled }) }),
  syncStatus: () => request<SyncStatus>('/sync/status'),
  sync: () => request<SyncRun>('/sync', { method: 'POST' }, 180_000),
  searchPreferences: () => request<SearchPreferences>('/search-preferences'),
  saveSearchPreferences: (data: SearchPreferences) =>
    request<SearchPreferences>('/search-preferences', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
};
