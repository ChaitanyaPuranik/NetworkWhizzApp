import { router } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { Button, ErrorText, Field, LinkText, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { normalizeEmail, validateEmail, validateNewPassword } from '@/lib/validation';

export default function SignUpScreen() {
  const { signUp } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit() {
    const cleanEmail = normalizeEmail(email);
    const cleanName = fullName.trim();
    const problem =
      (cleanName ? null : 'Enter your name.') ??
      validateEmail(cleanEmail) ??
      validateNewPassword(password, confirm);
    if (problem) {
      setError(problem);
      return;
    }
    setError(null);
    setLoading(true);
    const { error: authError } = await signUp(cleanName, cleanEmail, password);
    setLoading(false);
    if (authError) {
      setError(authError);
      return;
    }
    router.replace({ pathname: '/check-email', params: { email: cleanEmail } });
  }

  return (
    <Screen>
      <Title>Create your account</Title>
      <Subtitle>
        Sign up to get networking events matched to your career goals. We will email you a link to
        verify your address.
      </Subtitle>

      <Field
        label="Full name"
        value={fullName}
        onChangeText={setFullName}
        autoComplete="name"
        textContentType="name"
        placeholder="Your name"
      />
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
        autoComplete="new-password"
        textContentType="newPassword"
        placeholder="At least 8 characters"
      />
      <Field
        label="Confirm password"
        value={confirm}
        onChangeText={setConfirm}
        secureTextEntry
        autoCapitalize="none"
        autoComplete="new-password"
        textContentType="newPassword"
        placeholder="Re-enter your password"
        onSubmitEditing={onSubmit}
      />

      <ErrorText>{error}</ErrorText>
      <Button title="Sign up" onPress={onSubmit} loading={loading} />

      <View style={{ marginTop: 4 }}>
        <LinkText onPress={() => router.replace('/login')}>
          Already have an account? Log in
        </LinkText>
      </View>
    </Screen>
  );
}
