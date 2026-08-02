import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Secure HTTP client for backend communication.
///
/// Equipped with JWT interceptor for automatic token injection
/// and 401 handling for session expiration.
class ApiClient {
  final Dio _dio;
  final FlutterSecureStorage _storage;

  static const String _tokenKey = 'jwt_token';

  ApiClient({
    required String baseUrl,
    Duration? connectTimeout,
    Duration? receiveTimeout,
  })  : _dio = Dio(BaseOptions(
          baseUrl: baseUrl,
          connectTimeout: connectTimeout ?? const Duration(seconds: 10),
          receiveTimeout: receiveTimeout ?? const Duration(seconds: 10),
        )),
        _storage = const FlutterSecureStorage(
          aOptions: AndroidOptions(
            encryptedSharedPreferences: true,
          ),
          iOptions: IOSOptions(
            accessibility: KeychainAccessibility.first_unlock_this_device,
          ),
        ) {
    _initializeInterceptors();
  }

  /// Returns the underlying Dio instance for direct API calls.
  Dio get dio => _dio;

  /// Returns the secure storage instance.
  FlutterSecureStorage get storage => _storage;

  void _initializeInterceptors() {
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: _onRequest,
        onError: _onError,
      ),
    );
  }

  Future<void> _onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Inject JWT token from secure storage
    final token = await _storage.read(key: _tokenKey);
    if (token != null) {
      options.headers['Authorization'] = 'Bearer $token';
    }

    // Set default content type
    options.headers['Content-Type'] = 'application/json';
    options.headers['Accept'] = 'application/json';

    return handler.next(options);
  }

  Future<void> _onError(
    DioException e,
    ErrorInterceptorHandler handler,
  ) async {
    if (e.response?.statusCode == 401) {
      // Token expired or invalid - clear and trigger re-auth
      await _storage.delete(key: _tokenKey);
    }
    return handler.next(e);
  }

  /// Stores a JWT token securely.
  Future<void> saveToken(String token) async {
    await _storage.write(key: _tokenKey, value: token);
  }

  /// Retrieves the current JWT token.
  Future<String?> getToken() async {
    return _storage.read(key: _tokenKey);
  }

  /// Clears the stored JWT token.
  Future<void> clearToken() async {
    await _storage.delete(key: _tokenKey);
  }

  /// Checks if user is authenticated.
  Future<bool> isAuthenticated() async {
    final token = await getToken();
    return token != null && token.isNotEmpty;
  }
}
