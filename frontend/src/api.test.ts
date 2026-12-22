import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from './api';

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe('API client', () => {
  it('uses its own production origin even when a development API URL is configured', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => [] });
    vi.stubGlobal('fetch', fetchMock);
    vi.stubEnv('DEV', false);
    vi.stubEnv('VITE_API_BASE_URL', 'http://127.0.0.1:8000');
    vi.resetModules();
    const production = await import('./api');
    await production.api.jobs();
    expect(new URL(fetchMock.mock.calls[0][0]).origin).toBe(window.location.origin);
  });
  it('rejects a public API destination before transferring CV bytes', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    vi.stubEnv('VITE_API_BASE_URL', 'https://external.example');
    vi.resetModules();
    const guarded = await import('./api');
    await expect(
      guarded.api.importCV(
        new File(['%PDF-fictional'], 'fictional.pdf', { type: 'application/pdf' }),
        null,
      ),
    ).rejects.toThrow('API local de loopback');
    expect(fetchMock).not.toHaveBeenCalled();
  });
  it('uploads raw PDF bytes with a revision guard and without using the filename as a path', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ revision: 'new' }) });
    vi.stubGlobal('fetch', fetchMock);
    const file = new File(['%PDF-fictional'], '../../fictional.pdf', { type: 'application/pdf' });
    await api.importCV(file, null);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringMatching(/\/cv$/),
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/pdf', 'If-Match': 'none' },
        body: file,
      }),
    );
  });
  it('encodes filters without changing pagination', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => [] });
    vi.stubGlobal('fetch', fetchMock);
    await api.jobs(2, { q: 'Python & SQL', provider: 'greenhouse', min_score: '0' });
    const url = new URL(fetchMock.mock.calls[0][0] as string);
    expect(url.searchParams.get('q')).toBe('Python & SQL');
    expect(url.searchParams.get('offset')).toBe('40');
    expect(url.searchParams.get('min_score')).toBe('0');
  });

  it('distinguishes concurrent synchronization from a missing profile', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 409 }));
    await expect(api.sync()).rejects.toThrow('Ya hay una sincronización en curso');
    await expect(api.startSync()).rejects.toThrow('Ya hay una sincronización en curso');
  });
  it('reports a stale application without confusing it with profile setup', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 409 }));
    await expect(
      api.updateApplication(1, { notes: 'Test note', expected_updated_at: '2026-11-25T12:00:00Z' }),
    ).rejects.toThrow('La candidatura fue editada desde otra pestaña');
  });
  it('treats a missing profile as the first-run state', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 404 }));
    await expect(api.profile()).resolves.toBeNull();
  });

  it('reports database errors instead of treating them as an empty profile', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 503 }));
    await expect(api.profile()).rejects.toThrow('La base de datos no está disponible');
  });

  it('sends the expected method and JSON payload', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ id: 1 }) });
    vi.stubGlobal('fetch', fetchMock);
    const data = {
      skills: ['sql'],
      experience_years: 0,
      preferred_location: '',
      prefer_remote: true,
    };
    await api.saveProfile(data);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/profile'),
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify(data),
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  });

  it('maps network failures to a useful message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(api.jobs()).rejects.toThrow('Revisá que el backend esté iniciado');
  });

  it('maps validation errors without echoing input data', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422 }));
    await expect(api.match(1)).rejects.toThrow('Revisá los campos');
  });
});
