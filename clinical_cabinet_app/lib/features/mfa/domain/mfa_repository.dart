import '../domain/entities.dart';

abstract class MfaRepository {
  Future<MfaSetupPayload> setup({required String password});
  Future<void> confirm({required String code});
  Future<void> verify({required String code});
}