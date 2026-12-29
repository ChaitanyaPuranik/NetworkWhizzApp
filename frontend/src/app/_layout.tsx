import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';

import { AuthProvider, useAuth } from '@/lib/auth';

// After logging in, a guard flip sends the user to this screen (the dashboard).
// When it is not available (signed out) Expo Router falls back to the first available screen.
export const unstable_settings = { anchor: 'dashboard' };

SplashScreen.preventAutoHideAsync();

function RootNavigator() {
  const { status } = useAuth();

  useEffect(() => {
    if (status !== 'loading') SplashScreen.hideAsync();
  }, [status]);

  if (status === 'loading') return null;

  const signedIn = status === 'signedIn';
  const signedOut = !signedIn;

  // Screen order matters: when a guard flips, Expo Router sends the user to the
  // first screen that is still available, so the dashboard comes first.
  return (
    <Stack screenOptions={{ headerShown: false }}>
      {/* Home (/): always reachable, shows buttons to the other pages. */}
      <Stack.Screen name="index" />

      <Stack.Protected guard={signedIn}>
        <Stack.Screen name="dashboard" />
      </Stack.Protected>

      <Stack.Protected guard={signedOut}>
        <Stack.Screen name="login" />
        <Stack.Screen name="signup" />
        <Stack.Screen name="check-email" />
      </Stack.Protected>

      <Stack.Protected guard={signedIn}>
        <Stack.Screen name="profile" />
      </Stack.Protected>

      {/* Reachable in any state: the email-confirmation link lands here. */}
      <Stack.Screen name="auth/callback" />
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <AuthProvider>
      <StatusBar style="dark" />
      <RootNavigator />
    </AuthProvider>
  );
}
