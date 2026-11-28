import { Button, Screen, Subtitle, Title } from '@/components/ui';
import { useAuth } from '@/lib/auth';

export default function DashboardScreen() {
  const { user, signOut } = useAuth();

  return (
    <Screen>
      <Title>Dashboard</Title>
      <Subtitle>Signed in as {user?.email}</Subtitle>
      <Subtitle>Your personalized networking events will show up here.</Subtitle>

      <Button title="Sign out" variant="secondary" onPress={signOut} />
    </Screen>
  );
}
