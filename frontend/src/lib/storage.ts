import 'react-native-get-random-values';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as aesjs from 'aes-js';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

/**
 * Sessions can be bigger than SecureStore's ~2KB value limit, so on native we
 * encrypt the value with AES and keep the ciphertext in AsyncStorage while the
 * (small) encryption key lives in SecureStore (Keystore-backed on Android).
 */
class LargeSecureStore {
  private async encrypt(key: string, value: string) {
    const encryptionKey = crypto.getRandomValues(new Uint8Array(256 / 8));
    const cipher = new aesjs.ModeOfOperation.ctr(encryptionKey, new aesjs.Counter(1));
    const encrypted = cipher.encrypt(aesjs.utils.utf8.toBytes(value));
    await SecureStore.setItemAsync(key, aesjs.utils.hex.fromBytes(encryptionKey));
    return aesjs.utils.hex.fromBytes(encrypted);
  }

  private async decrypt(key: string, value: string) {
    const encryptionKeyHex = await SecureStore.getItemAsync(key);
    if (!encryptionKeyHex) return null;
    const cipher = new aesjs.ModeOfOperation.ctr(
      aesjs.utils.hex.toBytes(encryptionKeyHex),
      new aesjs.Counter(1),
    );
    const decrypted = cipher.decrypt(aesjs.utils.hex.toBytes(value));
    return aesjs.utils.utf8.fromBytes(decrypted);
  }

  async getItem(key: string) {
    const encrypted = await AsyncStorage.getItem(key);
    if (!encrypted) return null;
    return this.decrypt(key, encrypted);
  }

  async removeItem(key: string) {
    await AsyncStorage.removeItem(key);
    await SecureStore.deleteItemAsync(key);
  }

  async setItem(key: string, value: string) {
    const encrypted = await this.encrypt(key, value);
    await AsyncStorage.setItem(key, encrypted);
  }
}

const isWeb = Platform.OS === 'web';
const isServer = isWeb && typeof window === 'undefined';
const native = isWeb ? null : new LargeSecureStore();

/** Web: localStorage. Native: encrypted storage. Server render: nothing. */
export const storage = {
  async getItem(key: string) {
    if (isServer) return null;
    return native ? native.getItem(key) : AsyncStorage.getItem(key);
  },
  async setItem(key: string, value: string) {
    if (isServer) return;
    await (native ?? AsyncStorage).setItem(key, value);
  },
  async removeItem(key: string) {
    if (isServer) return;
    await (native ?? AsyncStorage).removeItem(key);
  },
};
