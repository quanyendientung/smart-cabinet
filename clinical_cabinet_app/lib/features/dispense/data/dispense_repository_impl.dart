import 'package:dio/dio.dart';

import '../../../core/error/failure.dart';
import '../../../core/network/api_endpoints.dart';
import '../domain/dispense_repository.dart';
import '../domain/entities.dart';

class DispenseRepositoryImpl implements DispenseRepository {
  final Dio _apiClient;

  DispenseRepositoryImpl({required Dio apiClient}) : _apiClient = apiClient;

  @override
  Future<DispenseResult> dispense(DispenseRequest request) async {
    try {
      final response = await _apiClient.post(
        ApiEndpoints.dispense,
        data: request.toJson(),
      );
      final data = response.data;
      if (data is Map<String, dynamic>) {
        return DispenseResult.fromJson(data);
      }
      throw ServerFailure('Unexpected dispense response shape', statusCode: 200);
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<Map<String, dynamic>?> verifyBadge({required String rfidUid}) async {
    try {
      final response = await _apiClient.post(
        '/api/v1/auth/verify-nurse',
        data: {'rfid_uid': rfidUid},
      );
      final data = response.data;
      if (data is Map<String, dynamic>) {
        return data;
      }
      return null;
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }
}