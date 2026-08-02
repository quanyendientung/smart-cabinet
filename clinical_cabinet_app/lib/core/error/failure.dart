import 'package:dio/dio.dart';

/// Base failure class for domain-level error handling.
sealed class Failure {
  final String message;
  const Failure(this.message);

  @override
  String toString() => message;
}

/// Network-related failures.
class NetworkFailure extends Failure {
  final int? statusCode;
  const NetworkFailure(super.message, {this.statusCode});
}

/// Authentication failures.
class AuthFailure extends Failure {
  const AuthFailure(super.message);
}

/// Server-side failures.
class ServerFailure extends Failure {
  final int? statusCode;
  const ServerFailure(super.message, {this.statusCode});
}

/// Validation failures.
class ValidationFailure extends Failure {
  final Map<String, String>? fieldErrors;
  const ValidationFailure(super.message, {this.fieldErrors});
}

/// Converts DioException to domain Failure.
Failure mapDioException(DioException e) {
  switch (e.type) {
    case DioExceptionType.connectionTimeout:
    case DioExceptionType.sendTimeout:
    case DioExceptionType.receiveTimeout:
      return const NetworkFailure(
        'Connection timed out. Please check your network.',
      );

    case DioExceptionType.badResponse:
      final statusCode = e.response?.statusCode;
      final data = e.response?.data;
      
      String message = 'An error occurred';
      if (data is Map && data.containsKey('detail')) {
        message = data['detail'].toString();
      }

      if (statusCode == 401) {
        return AuthFailure('Authentication failed. Please log in again.');
      } else if (statusCode == 403) {
        return const AuthFailure('Access denied. Insufficient permissions.');
      } else if (statusCode == 404) {
        return NetworkFailure('Resource not found.', statusCode: statusCode);
      } else if (statusCode == 422) {
        return ValidationFailure(message);
      } else if (statusCode != null && statusCode >= 500) {
        return ServerFailure(message, statusCode: statusCode);
      }
      return NetworkFailure(message, statusCode: statusCode);

    case DioExceptionType.cancel:
      return const NetworkFailure('Request was cancelled.');

    case DioExceptionType.connectionError:
      return const NetworkFailure(
        'Cannot connect to server. Please check your network.',
      );

    default:
      return NetworkFailure('An unexpected error occurred: ${e.message}');
  }
}
