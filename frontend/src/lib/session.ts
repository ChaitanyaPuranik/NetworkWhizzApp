import { api, ApiError } from './api';
import { storage } from './storage';

export type User = { id: string; email: string | null };

export type Session = {
  access_token: string;
  refresh_token: string;
  /** Seconds since 1970. */
  expires_at: number;
  user: User;
};

const KEY = 'networkwhizz.session';
const listeners = new Set<(session: Session | null) => void>();
let refreshing: Promise<Session | null> | null = null;

export function onSessionChange(listener: (session: Session | null) => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export async function loadSession(): Promise<Session | null> {
  try {
    const raw = await storage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

export async function setSession(session: Session | null) {
  if (session) await storage.setItem(KEY, JSON.stringify(session));
  else await storage.removeItem(KEY);
  listeners.forEach((listener) => listener(session));
}

async function refresh(current: Session) {
  try {
    const next = await api<Session>('/auth/refresh', {
      method: 'POST',
      body: { refresh_token: current.refresh_token },
    });
    // Do not restore a session the user signed out of while we were waiting.
    if (!(await loadSession())) return null;
    await setSession(next);
    return next;
  } catch (error) {
    // Only a rejected refresh token signs the user out, not a network problem.
    if (error instanceof ApiError && [400, 401, 403].includes(error.status)) {
      await setSession(null);
      return null;
    }
    throw error;
  }
}

/** A token that is still valid, refreshing it first if it is about to expire. */
export async function getAccessToken() {
  let session = await loadSession();
  if (session && session.expires_at - Date.now() / 1000 < 60) {
    // Refresh tokens are single use, so concurrent callers share one refresh.
    refreshing ??= refresh(session).finally(() => {
      refreshing = null;
    });
    session = await refreshing;
  }
  if (!session) throw new ApiError('Your session has expired. Log in again.', 401);
  return session.access_token;
}
