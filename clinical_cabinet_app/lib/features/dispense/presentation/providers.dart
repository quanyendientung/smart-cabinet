import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../data/dispense_repository_impl.dart';
import '../domain/dispense_repository.dart';
import '../domain/entities.dart';

final dispenseRepositoryProvider = Provider<DispenseRepository>((ref) {
  final dio = ref.watch(apiClientProvider).dio;
  return DispenseRepositoryImpl(apiClient: dio);
});

/// Holds the last dispense result so the UI can show a confirmation
/// banner after the operation completes.
final lastDispenseResultProvider = StateProvider<DispenseResult?>((ref) => null);