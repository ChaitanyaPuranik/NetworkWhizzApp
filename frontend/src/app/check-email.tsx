import { router, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { View } from 'react-native';

import { Button, ErrorText, InfoText, LinkText, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';

const RESEND_COOLDOWN_S = 60;

export default function CheckEmailScreen() {
  const { email } = useLocalSearchParams<{ email?: string }>();
  const { resendConfirmation } = useAuth();
  const [cooldown, setCooldown] = useState(RESEND_COOLDOWN_S);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  async function onResend() {
    if (!email) return;
    setLoading(true);
    const { error: resendError } = await resendConfirmation(email);
    setLoading(false);
    if (resendError) {
      setError(resendError);
      setInfo(null);
    } else {
      setError(null);
      setInfo('Sent again. Check your inbox (and spam folder).');
      setCooldown(RESEND_COOLDOWN_S);
    }
  }

  return (
    <Screen>
      <Title>Check your email</Title>
      <Subtitle>
        We sent a verification link to {email ? email : 'your email address'}. Open it on this
        device to finish creating your account and set up your profile.
      </Subtitle>

      <ErrorText>{error}</ErrorText>
      <InfoText>{info}</InfoText>

      {email ? (
        <Button
          title={cooldown > 0 ? `Resend email (${cooldown}s)` : 'Resend email'}
          variant="secondary"
          onPress={onResend}
          loading={loading}
          disabled={cooldown > 0}
        />
      ) : null}

      <View style={{ marginTop: 4 }}>
        <LinkText onPress={() => router.replace('/login')}>Back to log in</LinkText>
      </View>
    </Screen>
  );
}
