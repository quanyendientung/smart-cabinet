import 'package:dio/dio.dart';

import '../../../core/error/failure.dart';
import '../../../core/network/api_endpoints.dart';
import '../domain/entities.dart';
import '../domain/inventory_repository.dart';

class InventoryRepositoryImpl implements InventoryRepository {
  final Dio _apiClient;

  InventoryRepositoryImpl({required Dio apiClient}) : _apiClient = apiClient;

  @override
  Future<List<MedicationStock>> listStock({
    int limit = 100,
    String? stockStatus,
  }) async {
    try {
      final response = await _apiClient.get(
        ApiEndpoints.inventory,
        queryParameters: {
          'limit': limit,
          if (stockStatus != null && stockStatus.isNotEmpty)
            'stock_status': stockStatus,
        },
      );

      final data = response.data;
      final List<dynamic> rawItems;
      int total = 0;
      int lowStock = 0;
      int expiring = 0;

      if (data is Map<String, dynamic>) {
        final inv = data['inventory'];
        if (inv is List) {
          rawItems = inv;
        } else if (inv is Map && inv['items'] is List) {
          rawItems = List<dynamic>.from(inv['items'] as List);
        } else {
          rawItems = const [];
        }
        total = (data['total'] as num?)?.toInt() ?? rawItems.length;
        lowStock = (data['low_stock_count'] as num?)?.toInt() ?? 0;
        expiring = (data['expiring_count'] as num?)?.toInt() ?? 0;
      } else if (data is List) {
        rawItems = data;
      } else {
        rawItems = const [];
      }

      return rawItems
          .whereType<Map<String, dynamic>>()
          .map(MedicationStock.fromJson)
          .toList();
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }

  @override
  Future<InventorySummary> getSummary() async {
    try {
      final response = await _apiClient.get(
        ApiEndpoints.inventory,
        queryParameters: {'limit': 1},
      );
      final data = response.data;
      if (data is Map<String, dynamic>) {
        return InventorySummary(
          totalItems: (data['total'] as num?)?.toInt() ?? 0,
          lowStockCount: (data['low_stock_count'] as num?)?.toInt() ?? 0,
          expiringCount: (data['expiring_count'] as num?)?.toInt() ?? 0,
        );
      }
      return const InventorySummary(totalItems: 0, lowStockCount: 0, expiringCount: 0);
    } on DioException catch (e) {
      throw mapDioException(e);
    }
  }
}