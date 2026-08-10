/// Domain entities describing medication stock as the clinical staff app sees it.

class MedicationStock {
  final String id;
  final String medicationId;
  final String medicationName;
  final String? deviceName;
  final int quantity;
  final int minimumQuantity;
  final int? maximumQuantity;
  final String? lotNumber;
  final DateTime? expirationDate;
  final String? binLocation;
  final String stockStatus; // "out_of_stock" | "critical" | "low" | "normal"
  final bool isExpiringSoon;
  final int? daysUntilExpiry;
  final double unitCost;

  const MedicationStock({
    required this.id,
    required this.medicationId,
    required this.medicationName,
    this.deviceName,
    required this.quantity,
    required this.minimumQuantity,
    this.maximumQuantity,
    this.lotNumber,
    this.expirationDate,
    this.binLocation,
    required this.stockStatus,
    required this.isExpiringSoon,
    this.daysUntilExpiry,
    required this.unitCost,
  });

  factory MedicationStock.fromJson(Map<String, dynamic> json) {
    DateTime? parseDate(dynamic v) {
      if (v == null) return null;
      try {
        return DateTime.parse(v.toString());
      } catch (_) {
        return null;
      }
    }

    return MedicationStock(
      id: (json['id'] ?? '').toString(),
      medicationId: (json['medication_id'] ?? '').toString(),
      medicationName: (json['medication_name'] ?? json['medication_id'] ?? '').toString(),
      deviceName: json['device_name'] as String?,
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      minimumQuantity: (json['minimum_quantity'] as num?)?.toInt() ?? 0,
      maximumQuantity: (json['maximum_quantity'] as num?)?.toInt(),
      lotNumber: json['lot_number'] as String?,
      expirationDate: parseDate(json['expiration_date']),
      binLocation: json['bin_location'] as String?,
      stockStatus: (json['stock_status'] ?? 'normal').toString(),
      isExpiringSoon: json['is_expiring_soon'] == true,
      daysUntilExpiry: (json['days_until_expiry'] as num?)?.toInt(),
      unitCost: (json['unit_cost'] as num?)?.toDouble() ?? 0.0,
    );
  }

  bool get isLowOrCritical =>
      stockStatus == 'low' ||
      stockStatus == 'critical' ||
      stockStatus == 'out_of_stock';
}

class InventorySummary {
  final int totalItems;
  final int lowStockCount;
  final int expiringCount;

  const InventorySummary({
    required this.totalItems,
    required this.lowStockCount,
    required this.expiringCount,
  });
}