import '../entities.dart';

/// Abstract repository for authentication operations.
abstract class AuthRepository {
  /// Authenticates a nurse with employee ID and PIN.
  Future<Nurse> loginWithCredentials({
    required String employeeId,
    required String pin,
  });

  /// Authenticates using RFID badge.
  Future<Nurse> loginWithRfid({
    required String rfidUid,
  });

  /// Logs out the current user.
  Future<void> logout();

  /// Checks if user has an active session.
  Future<bool> isAuthenticated();

  /// Gets the current authenticated nurse.
  Future<Nurse?> getCurrentNurse();
}
