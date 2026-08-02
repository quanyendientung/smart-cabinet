import 'package:equatable/equatable.dart';

/// Nurse/Clinical staff entity.
class Nurse extends Equatable {
  final String id;
  final String employeeId;
  final String fullName;
  final String department;
  final String role;

  const Nurse({
    required this.id,
    required this.employeeId,
    required this.fullName,
    required this.department,
    required this.role,
  });

  @override
  List<Object?> get props => [id, employeeId, fullName, department, role];
}
