import '../entities.dart';

abstract class InventoryRepository {
  Future<List<MedicationStock>> listStock({
    int limit = 100,
    String? stockStatus,
  });

  Future<InventorySummary> getSummary();
}