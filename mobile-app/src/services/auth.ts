import * as SecureStore from 'expo-secure-store';
import * as LocalAuthentication from 'expo-local-authentication';
import * as Crypto from 'expo-crypto';
import { apiClient } from './api';
import { User, AuthTokens, LoginCredentials, BiometricAuthResult } from '../types';

class AuthService {
  private readonly ACCESS_TOKEN_KEY = 'accessToken';
  private readonly REFRESH_TOKEN_KEY = 'refreshToken';
  private readonly USER_KEY = 'currentUser';

  async login(credentials: LoginCredentials): Promise<User> {
    const formData = new URLSearchParams();
    formData.append('username', credentials.username);
    formData.append('password', credentials.password);

    const response = await apiClient.post<AuthTokens>('/auth/login', formData.toString(), {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    } as never);

    await this.storeTokens(response);
    const user = await this.getCurrentUser();
    return user;
  }

  async logout(): Promise<void> {
    try {
      await apiClient.post('/auth/logout');
    } catch (error) {
      // Ignore logout errors
    }
    await this.clearStorage();
  }

  async refreshToken(): Promise<string> {
    const refreshToken = await SecureStore.getItemAsync(this.REFRESH_TOKEN_KEY);
    if (!refreshToken) {
      throw new Error('No refresh token available');
    }

    const response = await apiClient.post<AuthTokens>(
      '/auth/refresh',
      {},
      { headers: { Authorization: `Bearer ${refreshToken}` } } as never
    );

    await this.storeTokens(response);
    return response.accessToken;
  }

  async getCurrentUser(): Promise<User> {
    const user = await apiClient.get<User>('/users/me');
    await SecureStore.setItemAsync(this.USER_KEY, JSON.stringify(user));
    return user;
  }

  async getStoredUser(): Promise<User | null> {
    const userJson = await SecureStore.getItemAsync(this.USER_KEY);
    if (userJson) {
      return JSON.parse(userJson);
    }
    return null;
  }

  async isAuthenticated(): Promise<boolean> {
    const token = await SecureStore.getItemAsync(this.ACCESS_TOKEN_KEY);
    return !!token;
  }

  // Biometric Authentication
  async isBiometricAvailable(): Promise<boolean> {
    const compatible = await LocalAuthentication.hasHardwareAsync();
    const enrolled = await LocalAuthentication.isEnrolledAsync();
    return compatible && enrolled;
  }

  async getBiometricType(): Promise<'fingerprint' | 'face' | 'iris' | null> {
    const types = await LocalAuthentication.supportedAuthenticationTypesAsync();
    
    if (types.includes(LocalAuthentication.AuthenticationType.FACIAL_RECOGNITION)) {
      return 'face';
    }
    if (types.includes(LocalAuthentication.AuthenticationType.FINGERPRINT)) {
      return 'fingerprint';
    }
    if (types.includes(LocalAuthentication.AuthenticationType.IRIS)) {
      return 'iris';
    }
    return null;
  }

  async authenticateWithBiometric(reason: string): Promise<BiometricAuthResult> {
    try {
      const result = await LocalAuthentication.authenticateAsync({
        promptMessage: reason,
        fallbackLabel: 'Use Password',
        disableDeviceFallback: true,
        cancelLabel: 'Cancel',
      });

      return {
        success: result.success,
        error: result.success ? undefined : 'Authentication failed',
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Unknown error',
      };
    }
  }

  async setupBiometric(): Promise<boolean> {
    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: 'Authenticate to enable biometric login',
    });
    return result.success;
  }

  // Token management
  private async storeTokens(tokens: AuthTokens): Promise<void> {
    await SecureStore.setItemAsync(this.ACCESS_TOKEN_KEY, tokens.accessToken);
    if (tokens.refreshToken) {
      await SecureStore.setItemAsync(this.REFRESH_TOKEN_KEY, tokens.refreshToken);
    }
  }

  private async clearStorage(): Promise<void> {
    await SecureStore.deleteItemAsync(this.ACCESS_TOKEN_KEY);
    await SecureStore.deleteItemAsync(this.REFRESH_TOKEN_KEY);
    await SecureStore.deleteItemAsync(this.USER_KEY);
  }

  // Password utilities
  async hashPassword(password: string): Promise<string> {
    return Crypto.digestStringAsync(Crypto.CryptoDigestAlgorithm.SHA256, password);
  }

  async validatePasswordStrength(password: string): Promise<{ valid: boolean; errors: string[] }> {
    const errors: string[] = [];

    if (password.length < 8) {
      errors.push('Password must be at least 8 characters');
    }
    if (!/[A-Z]/.test(password)) {
      errors.push('Password must contain at least one uppercase letter');
    }
    if (!/[a-z]/.test(password)) {
      errors.push('Password must contain at least one lowercase letter');
    }
    if (!/[0-9]/.test(password)) {
      errors.push('Password must contain at least one number');
    }

    return {
      valid: errors.length === 0,
      errors,
    };
  }
}

export const authService = new AuthService();
export default authService;
