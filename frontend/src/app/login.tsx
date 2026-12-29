import { Link, router } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';

import {
  Button,
  colors,
  ErrorText,
  Field,
  InfoText,
  LinkText,
  Screen,
  Subtitle,
  Title,
} from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { normalizeEmail, validateEmail } from '@/lib/validation';

export default function LoginScreen() {
  const { signIn, resendConfirmation } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [unconfirmed, setUnconfirmed] = useState(false);
  const [loading, setLoading] = useState(false);

  async function onSubmit() {
    const cleanEmail = normalizeEmail(email);
    const problem = validateEmail(cleanEmail) ?? (password ? null : 'Enter your password.');
    if (problem) {
      setError(problem);
      return;
    }
    setError(null);
    setInfo(null);
    setUnconfirmed(false);
    setLoading(true);
    const { error: authError } = await signIn(cleanEmail, password);
    setLoading(false);
    // On success the auth guard in the root layout moves us to the dashboard
    // (or the profile page if the profile is not finished yet).
    if (authError) {
      if (/not confirmed/i.test(authError)) {
        setUnconfirmed(true);
        setError('Please verify your email first. Check your inbox for the confirmation link.');
      } else if (/invalid login credentials/i.test(authError)) {
        setError('Incorrect email or password.');
      } else {
        setError(authError);
      }
    }
  }

  async function onResend() {
    const { error: resendError } = await resendConfirmation(normalizeEmail(email));
    if (resendError) setError(resendError);
    else {
      setError(null);
      setInfo('Verification email sent. Check your inbox.');
    }
  }

  return (
    <Screen>
      <Title>Welcome back</Title>
      <Subtitle>Log in to see events picked for you.</Subtitle>

      <Field
        label="Email"
        value={email}
        onChangeText={setEmail}
        autoCapitalize="none"
        autoComplete="email"
        keyboardType="email-address"
        textContentType="emailAddress"
        placeholder="you@example.com"
      />
      <Field
        label="Password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="current-password"
        textContentType="password"
        placeholder="Your password"
        onSubmitEditing={onSubmit}
      />

      <ErrorText>{error}</ErrorText>
      <InfoText>{info}</InfoText>
      <Button title="Log in" onPress={onSubmit} loading={loading} />

      <View style={{ gap: 12, marginTop: 4 }}>
        {unconfirmed ? <LinkText onPress={onResend}>Resend verification email</LinkText> : null}
        <LinkText onPress={() => router.replace('/signup')}>
          New here? Create an account
        </LinkText>
      </View>

      {/* Logo.dev's free plan requires this link on a public page. */}
      <Text style={{ fontSize: 12, color: colors.muted, textAlign: 'center' }}>
        <Link href="https://logo.dev" target="_blank">
          Company search by Logo.dev
        </Link>
      </Text>
    </Screen>
  );
}
