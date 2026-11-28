import { router } from 'expo-router';

import { Button, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';

/** Home (`/`): a simple launcher with buttons to the other pages. */
export default function HomeScreen() {
  const { status, user, signOut } = useAuth();
  const signedIn = status === 'signedIn';

  return (
    <Screen>
      <Title>NetworkWhizzApp</Title>
      <Subtitle>
        {signedIn ? `Signed in as ${user?.email}` : 'You are not signed in.'}
      </Subtitle>

      {signedIn ? (
        <>
          <Button title="Dashboard" onPress={() => router.push('/dashboard')} />
          <Button title="Profile" onPress={() => router.push('/profile')} />
          <Button title="Sign out" variant="secondary" onPress={signOut} />
        </>
      ) : (
        <>
          <Button title="Log in" onPress={() => router.push('/login')} />
          <Button title="Sign up" variant="secondary" onPress={() => router.push('/signup')} />
        </>
      )}
    </Screen>
  );
}
