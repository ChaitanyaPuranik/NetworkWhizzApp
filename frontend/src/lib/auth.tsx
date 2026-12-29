import * as Linking from 'expo-linking';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { api, errorMessage } from './api';
import { getAccessToken, loadSession, onSessionChange, setSession, type Session, type User } from './session';
import { storage } from './storage';

export type AuthStatus = 'loading' | 'signedOut' | 'signedIn';

type AuthResult = { error: string | null };

type AuthContextValue = {
  status: AuthStatus;
  user: User | null;
  signUp: (fullName: string, email: string, password: string) => Promise<AuthResult>;
  signIn: (email: string, password: string) => Promise<AuthResult>;
  signOut: () => Promise<void>;
  resendConfirmation: (email: string) => Promise<AuthResult>;
  /** Finishes email verification. False if this device did not start the sign-up. */
  verifyEmail: (code: string) => Promise<boolean>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

const VERIFIER_KEY = 'networkwhizz.verifier';

/** Where the email-confirmation link sends the user back to (app deep link or web URL). */
function callbackUrl() {
  return Linking.createURL('/auth/callback');
}

async function attempt(action: () => Promise<void>): Promise<AuthResult> {
  try {
    await action();
    return { error: null };
  } catch (error) {
    return { error: errorMessage(error) };
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSessionState] = useState<Session | null>(null);
  const [sessionLoaded, setSessionLoaded] = useState(false);

  useEffect(() => {
    const unsubscribe = onSessionChange(setSessionState);
    loadSession().then((stored) => {
      setSessionState(stored);
      setSessionLoaded(true);
    });
    return unsubscribe;
  }, []);

  const status: AuthStatus = !sessionLoaded ? 'loading' : session ? 'signedIn' : 'signedOut';

  const signUp = useCallback(
    (fullName: string, email: string, password: string) =>
      attempt(async () => {
        const result = await api<{ code_verifier: string; session: Session | null }>(
          '/auth/signup',
          {
            method: 'POST',
            body: { full_name: fullName, email, password, redirect_to: callbackUrl() },
          },
        );
        await storage.setItem(VERIFIER_KEY, result.code_verifier);
        if (result.session) await setSession(result.session);
      }),
    [],
  );

  const signIn = useCallback(
    (email: string, password: string) =>
      attempt(async () => {
        await setSession(
          await api<Session>('/auth/login', { method: 'POST', body: { email, password } }),
        );
      }),
    [],
  );

  const signOut = useCallback(async () => {
    // Tell the server, but sign out on this device even if it cannot be reached.
    try {
      await api('/auth/logout', { method: 'POST', token: await getAccessToken() });
    } catch {}
    await setSession(null);
  }, []);

  const resendConfirmation = useCallback(
    (email: string) =>
      attempt(async () => {
        await api('/auth/resend', {
          method: 'POST',
          body: { email, redirect_to: callbackUrl() },
        });
      }),
    [],
  );

  const verifyEmail = useCallback(async (code: string) => {
    const verifier = await storage.getItem(VERIFIER_KEY);
    if (!verifier) return false;
    try {
      const next = await api<Session>('/auth/exchange', {
        method: 'POST',
        body: { code, code_verifier: verifier },
      });
      await storage.removeItem(VERIFIER_KEY);
      await setSession(next);
      return true;
    } catch {
      return false;
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user: session?.user ?? null,
      signUp,
      signIn,
      signOut,
      resendConfirmation,
      verifyEmail,
    }),
    [status, session, signUp, signIn, signOut, resendConfirmation, verifyEmail],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}
