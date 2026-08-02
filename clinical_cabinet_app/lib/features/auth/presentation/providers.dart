import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/network/api_client.dart';
import '../../../core/storage/secure_storage.dart';
import '../data/auth_repository_impl.dart';
import '../domain/auth_repository.dart';
import '../domain/entities.dart';

/// Provider for ApiClient.
final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient(
    baseUrl: const String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://localhost:8000',
    ),
  );
});

/// Provider for SecureStorageService.
final secureStorageProvider = Provider<SecureStorageService>((ref) {
  return SecureStorageService();
});

/// Provider for AuthRepository.
final authRepositoryProvider = Provider<AuthRepository>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  final storage = ref.watch(secureStorageProvider);
  return AuthRepositoryImpl(
    apiClient: apiClient.dio,
    storage: storage,
  );
});

/// Auth state.
sealed class AuthState {
  const AuthState();
}

class AuthInitial extends AuthState {
  const AuthInitial();
}

class AuthLoading extends AuthState {
  const AuthLoading();
}

class AuthAuthenticated extends AuthState {
  final Nurse nurse;
  const AuthAuthenticated(this.nurse);
}

class AuthUnauthenticated extends AuthState {
  final String? message;
  const AuthUnauthenticated([this.message]);
}

class AuthError extends AuthState {
  final String message;
  const AuthError(this.message);
}

/// Auth notifier for state management.
class AuthNotifier extends StateNotifier<AuthState> {
  final AuthRepository _repository;

  AuthNotifier(this._repository) : super(const AuthInitial());

  /// Attempts login with employee ID and PIN.
  Future<void> loginWithCredentials({
    required String employeeId,
    required String pin,
  }) async {
    state = const AuthLoading();

    try {
      final nurse = await _repository.loginWithCredentials(
        employeeId: employeeId,
        pin: pin,
      );
      state = AuthAuthenticated(nurse);
    } catch (e) {
      state = AuthError(e.toString());
    }
  }

  /// Attempts login with RFID badge.
  Future<void> loginWithRfid({required String rfidUid}) async {
    state = const AuthLoading();

    try {
      final nurse = await _repository.loginWithRfid(rfidUid: rfidUid);
      state = AuthAuthenticated(nurse);
    } catch (e) {
      state = AuthError(e.toString());
    }
  }

  /// Logs out the current user.
  Future<void> logout() async {
    await _repository.logout();
    state = const AuthUnauthenticated();
  }

  /// Checks authentication status on app start.
  Future<void> checkAuthStatus() async {
    final isAuth = await _repository.isAuthenticated();
    if (isAuth) {
      final nurse = await _repository.getCurrentNurse();
      if (nurse != null) {
        state = AuthAuthenticated(nurse);
        return;
      }
    }
    state = const AuthUnauthenticated();
  }
}

/// Provider for AuthNotifier.
final authNotifierProvider =
    StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  final repository = ref.watch(authRepositoryProvider);
  return AuthNotifier(repository);
});

/// Convenience provider for current nurse.
final currentNurseProvider = Provider<Nurse?>((ref) {
  final authState = ref.watch(authNotifierProvider);
  return authState.maybeWhen(
    authenticated: (nurse) => nurse,
    orElse: () => null,
  );
});

/// Provider for checking if user is authenticated.
final isAuthenticatedProvider = Provider<bool>((ref) {
  final authState = ref.watch(authNotifierProvider);
  return authState.maybeWhen(
    authenticated: (_) => true,
    orElse: () => false,
  );
});
