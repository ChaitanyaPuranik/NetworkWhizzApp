import { router } from 'expo-router';

import { Button, Screen, Title } from '@/components/ui';

export default function ProfileScreen() {
  return (
    <Screen>
      <Title>Profile Page</Title>
      <Button title="Continue to dashboard" onPress={() => router.replace('/dashboard')} />
    </Screen>
  );
}
