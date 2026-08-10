import 'package:dio/dio.dart';

import '../../../core/error/failure.dart';
import '../domain/entities.dart';
import '../domain/mfa_repository.dart';

class MfaRepositoryImpl implements MfaRepository {
  final Dio _apiClient;

  MfaRepositoryImpl({required Dio apiClient}) : _apiClient = apiClient;

  @override
  Future<MfaSetupPayload> setup({required String password}) async {
    try {
      final response = await _apiClient.post(
        '/api/v1/auth/mfa/setup',
        data: {'password': password},
      );
      final data = response.data;
      if (data is Map<String, dynamic>) {
        return MfaSetupPayload.fromJson(data);
      }
      throw ServerFailure('Unexpected MFA setup response', statusCode: 200);
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<void> confirm({required String code}) async {
    try {
      await _apiClient.post(
        '/api/v1/auth/mfa/confirm',
        data: {'code': code},
      );
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<void> verify({required String code}) async {
    try {
      await _apiClient.post(
        '/api/v1/auth/mfa/verify',
        data: {'code': code},
      );
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }
}