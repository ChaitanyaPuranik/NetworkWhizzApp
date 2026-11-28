import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Platform, View } from 'react-native';

import { Button, colors, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { supabase } from '@/lib/supabase';

const EXPIRED = 'This verification link is invalid or has expired. Log in to request a new one.';
const FALLBACK =
  'We could not sign you in from this link. If you already verified your email, just log in.';

/**
 * The email-confirmation link lands here.
 * - Web: supabase-js exchanges the ?code= automatically during client init.
 * - Native: we exchange the code ourselves (PKCE).
 * Once a session exists we route to the profile page.
 */
export default function AuthCallbackScreen() {
  const { status } = useAuth();
  const params = useLocalSearchParams<{
    code?: string;
    error?: string;
    error_code?: string;
    error_description?: string;
  }>();
  const [error, setError] = useState<string | null>(null);
  const exchangeStarted = useRef(false);

  // Email verified and signed in -> show the Profile page.
  useEffect(() => {
    if (status === 'signedIn') router.replace('/profile');
  }, [status]);

  // Not signed in -> finish the code exchange (native) or report the failure.
  useEffect(() => {
    if (status !== 'signedOut') return;

    if (params.error || params.error_code || params.error_description) {
      setError(params.error_code === 'otp_expired' ? EXPIRED : FALLBACK);
      return;
    }

    if (Platform.OS !== 'web' && params.code) {
      if (exchangeStarted.current) return;
      exchangeStarted.current = true;
      supabase.auth.exchangeCodeForSession(params.code).then(({ error: exchangeError }) => {
        if (exchangeError) setError(FALLBACK);
      });
      return;
    }

    setError(FALLBACK);
  }, [status, params.code, params.error, params.error_code, params.error_description]);

  if (error) {
    return (
      <Screen>
        <Title>Almost there</Title>
        <Subtitle>{error}</Subtitle>
        <Button title="Go to log in" onPress={() => router.replace('/login')} />
      </Screen>
    );
  }

  return (
    <Screen>
      <View style={{ alignItems: 'center', gap: 16, paddingVertical: 24 }}>
        <ActivityIndicator size="large" color={colors.primary} />
        <Subtitle>Verifying your email…</Subtitle>
      </View>
    </Screen>
  );
}
