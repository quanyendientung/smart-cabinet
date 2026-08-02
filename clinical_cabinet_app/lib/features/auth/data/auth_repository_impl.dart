import 'package:dio/dio.dart';
import '../../../core/network/api_endpoints.dart';
import '../../../core/storage/secure_storage.dart';
import '../../../core/error/failure.dart';
import '../domain/entities.dart';
import '../domain/auth_repository.dart';

/// Implementation of AuthRepository using Dio HTTP client.
class AuthRepositoryImpl implements AuthRepository {
  final Dio _apiClient;
  final SecureStorageService _storage;

  AuthRepositoryImpl({
    required Dio apiClient,
    required SecureStorageService storage,
  })  : _apiClient = apiClient,
        _storage = storage;

  @override
  Future<Nurse> loginWithCredentials({
    required String employeeId,
    required String pin,
  }) async {
    try {
      final response = await _apiClient.post(
        ApiEndpoints.nurseLogin,
        data: {
          'employee_id': employeeId,
          'pin': pin,
        },
      );

      final data = response.data as Map<String, dynamic>;
      
      // Save tokens
      final accessToken = data['access_token'] as String;
      final refreshToken = data['refresh_token'] as String?;
      
      await _storage.saveToken(accessToken);
      if (refreshToken != null) {
        await _storage.saveRefreshToken(refreshToken);
      }
      await _storage.saveUserId(data['user_id'] as String);

      return Nurse(
        id: data['user_id'] as String,
        employeeId: employeeId,
        fullName: data['full_name'] as String? ?? 'Unknown',
        department: data['department'] as String? ?? 'General',
        role: data['role'] as String? ?? 'nurse',
      );
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<Nurse> loginWithRfid({required String rfidUid}) async {
    try {
      final response = await _apiClient.post(
        ApiEndpoints.login,
        data: {
          'rfid_uid': rfidUid,
        },
      );

      final data = response.data as Map<String, dynamic>;
      
      await _storage.saveToken(data['access_token'] as String);

      return Nurse(
        id: data['user_id'] as String,
        employeeId: data['employee_id'] as String? ?? '',
        fullName: data['full_name'] as String? ?? 'Unknown',
        department: data['department'] as String? ?? 'General',
        role: data['role'] as String? ?? 'nurse',
      );
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<void> logout() async {
    try {
      // Notify backend
      await _apiClient.post(ApiEndpoints.logout);
    } catch (_) {
      // Ignore backend errors during logout
    } finally {
      // Clear local storage regardless
      await _storage.clearAll();
    }
  }

  @override
  Future<bool> isAuthenticated() async {
    final token = await _storage.getToken();
    return token != null && token.isNotEmpty;
  }

  @override
  Future<Nurse?> getCurrentNurse() async {
    final userId = await _storage.getUserId();
    if (userId == null) return null;

    // In production, this would fetch from a /me endpoint
    // For now, return minimal cached data
    return Nurse(
      id: userId,
      employeeId: '',
      fullName: 'Cached User',
      department: 'Unknown',
      role: 'nurse',
    );
  }
}
