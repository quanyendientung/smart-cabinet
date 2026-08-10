import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../data/mfa_repository_impl.dart';
import '../domain/mfa_repository.dart';

final mfaRepositoryProvider = Provider<MfaRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  return MfaRepositoryImpl(apiClient: dio);
});