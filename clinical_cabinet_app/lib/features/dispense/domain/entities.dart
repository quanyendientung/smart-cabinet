/// Dispense request describing a single dispensing action for the cabinet.

class DispenseRequest {
  final String medicationId;
  final String? orderId;
  final String? binId;
  final int quantity;
  final String? notes;

  const DispenseRequest({
    required this.medicationId,
    required this.quantity,
    this.orderId,
    this.binId,
    this.notes,
  });

  Map<String, dynamic> toJson() => {
        'medication_id': medicationId,
        'quantity': quantity,
        if (orderId != null) 'order_id': orderId,
        if (binId != null) 'bin_id': binId,
        if (notes != null) 'notes': notes,
      };
}

class DispenseResult {
  final String id;
  final String medicationCode;
  final int quantity;
  final bool success;
  final String? failureReason;
  final DateTime timestamp;

  const DispenseResult({
    required this.id,
    required this.medicationCode,
    required this.quantity,
    required this.success,
    this.failureReason,
    required this.timestamp,
  });

  factory DispenseResult.fromJson(Map<String, dynamic> json) {
    return DispenseResult(
      id: (json['id'] ?? json['event_id'] ?? '').toString(),
      medicationCode: (json['medication_code'] ?? '').toString(),
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      success: json['success'] == true,
      failureReason: json['failure_reason'] as String?,
      timestamp: DateTime.tryParse((json['timestamp'] ?? '').toString()) ??
          DateTime.now(),
    );
  }
}