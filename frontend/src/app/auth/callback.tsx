import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, View } from 'react-native';

import { Button, colors, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';

const EXPIRED = 'This verification link is invalid or has expired. Log in to request a new one.';
const FALLBACK = 'If your email is now verified, log in to continue.';

/** The email-confirmation link lands here with a one-time ?code=. */
export default function AuthCallbackScreen() {
  const { status, verifyEmail } = useAuth();
  const params = useLocalSearchParams<{
    code?: string;
    error?: string;
    error_code?: string;
  }>();
  const [message, setMessage] = useState<string | null>(null);
  const exchangeStarted = useRef(false);

  // Email verified and signed in -> show the Profile page.
  useEffect(() => {
    if (status === 'signedIn') router.replace('/profile');
  }, [status]);

  // Not signed in -> exchange the code, or explain what to do next.
  useEffect(() => {
    if (status !== 'signedOut' || exchangeStarted.current) return;

    if (params.error || params.error_code) {
      setMessage(params.error_code === 'otp_expired' ? EXPIRED : FALLBACK);
      return;
    }

    if (!params.code) {
      setMessage(FALLBACK);
      return;
    }

    exchangeStarted.current = true;
    verifyEmail(params.code).then((signedIn) => {
      if (!signedIn) setMessage(FALLBACK);
    });
  }, [status, params.code, params.error, params.error_code, verifyEmail]);

  if (message) {
    return (
      <Screen>
        <Title>Almost there</Title>
        <Subtitle>{message}</Subtitle>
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
