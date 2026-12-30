import { Redirect, router } from 'expo-router';

import { Button, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';

/** Home (`/`): the way in. Signed-in users go straight to their events. */
export default function HomeScreen() {
  const { status } = useAuth();

  if (status === 'signedIn') return <Redirect href="/dashboard" />;

  return (
    <Screen>
      <Title>NetworkWhizzApp</Title>
      <Subtitle>Find networking events that match your career.</Subtitle>
      <Button title="Log in" onPress={() => router.push('/login')} />
      <Button title="Sign up" variant="secondary" onPress={() => router.push('/signup')} />
    </Screen>
  );
}
