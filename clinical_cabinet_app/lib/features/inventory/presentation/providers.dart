import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../data/inventory_repository_impl.dart';
import '../domain/entities.dart';
import '../domain/inventory_repository.dart';

final inventoryRepositoryProvider = Provider<InventoryRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  return InventoryRepositoryImpl(apiClient: dio);
});

final inventoryListProvider = FutureProvider.autoDispose<List<MedicationStock>>((ref) {
  return ref.watch(inventoryRepositoryProvider).listStock();
});

final inventorySummaryProvider = FutureProvider.autoDispose<InventorySummary>((ref) {
  return ref.watch(inventoryRepositoryProvider).getSummary();
});