import '../domain/entities.dart';

abstract class DispenseRepository {
  /// Submit a dispense request. The backend enforces the two-person
  /// rule and the face/RFID verification pipeline; the client only
  /// needs to record *what* is being requested.
  Future<DispenseResult> dispense(DispenseRequest request);

  /// Lightweight RFID badge lookup used by the home screen's "tap badge"
  /// affordance. Maps to ``POST /api/v1/auth/verify-nurse`` which the
  /// backend exposes for backward compatibility.
  Future<Map<String, dynamic>?> verifyBadge({required String rfidUid});
}