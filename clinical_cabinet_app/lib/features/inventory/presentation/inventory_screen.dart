import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_colors.dart';
import '../domain/entities.dart';
import 'providers.dart';

class InventoryScreen extends ConsumerWidget {
  const InventoryScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final stockAsync = ref.watch(inventoryListProvider);
    final summaryAsync = ref.watch(inventorySummaryProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Inventory'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Refresh',
            onPressed: () {
              ref.invalidate(inventoryListProvider);
              ref.invalidate(inventorySummaryProvider);
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(inventoryListProvider);
          ref.invalidate(inventorySummaryProvider);
          await ref.read(inventoryListProvider.future).catchError((_) => <MedicationStock>[]);
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _SummaryRow(summaryAsync: summaryAsync),
            const SizedBox(height: 16),
            Text(
              'Stock Levels',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            stockAsync.when(
              loading: () => const Padding(
                padding: EdgeInsets.symmetric(vertical: 32),
                child: Center(child: CircularProgressIndicator()),
              ),
              error: (e, _) => _ErrorPanel(message: e.toString(), onRetry: () {
                ref.invalidate(inventoryListProvider);
              }),
              data: (items) {
                if (items.isEmpty) {
                  return const Padding(
                    padding: EdgeInsets.symmetric(vertical: 32),
                    child: Center(child: Text('No inventory items')),
                  );
                }
                return Column(
                  children: items
                      .map((item) => _InventoryCard(item: item))
                      .toList(),
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _SummaryRow extends StatelessWidget {
  final AsyncValue<InventorySummary> summaryAsync;

  const _SummaryRow({required this.summaryAsync});

  @override
  Widget build(BuildContext context) {
    return summaryAsync.when(
      loading: () => const SizedBox(
        height: 96,
        child: Center(child: CircularProgressIndicator()),
      ),
      error: (_, __) => const SizedBox.shrink(),
      data: (s) => Row(
        children: [
          Expanded(child: _StatCard(label: 'Items', value: s.totalItems, color: AppColors.primary)),
          const SizedBox(width: 12),
          Expanded(child: _StatCard(label: 'Low Stock', value: s.lowStockCount, color: AppColors.error)),
          const SizedBox(width: 12),
          Expanded(child: _StatCard(label: 'Expiring', value: s.expiringCount, color: AppColors.warning)),
        ],
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  final String label;
  final int value;
  final Color color;

  const _StatCard({required this.label, required this.value, required this.color});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: 4),
            Text(
              '$value',
              style: Theme.of(context).textTheme.headlineMedium?.copyWith(color: color),
            ),
          ],
        ),
      ),
    );
  }
}

class _InventoryCard extends StatelessWidget {
  final MedicationStock item;

  const _InventoryCard({required this.item});

  @override
  Widget build(BuildContext context) {
    final stockColor = switch (item.stockStatus) {
      'out_of_stock' => AppColors.error,
      'critical' => AppColors.error,
      'low' => AppColors.warning,
      _ => AppColors.success,
    };

    return Card(
      margin: const EdgeInsets.symmetric(vertical: 4),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    item.medicationName,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(
                    color: stockColor.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    _stockLabel(item.stockStatus),
                    style: TextStyle(color: stockColor, fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                ),
              ],
            ),
            if (item.lotNumber != null || item.binLocation != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  [
                    if (item.binLocation != null) 'Bin ${item.binLocation}',
                    if (item.lotNumber != null) 'Lot ${item.lotNumber}',
                  ].join(' • '),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: _QuantityBar(
                    quantity: item.quantity,
                    maximum: item.maximumQuantity ?? (item.minimumQuantity * 4),
                    color: stockColor,
                  ),
                ),
                const SizedBox(width: 12),
                Text(
                  '${item.quantity} units',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(color: stockColor),
                ),
              ],
            ),
            if (item.expirationDate != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Row(
                  children: [
                    Icon(
                      Icons.event_outlined,
                      size: 16,
                      color: item.isExpiringSoon ? AppColors.warning : AppColors.onBackground.withOpacity(0.6),
                    ),
                    const SizedBox(width: 4),
                    Text(
                      _expiryLabel(item),
                      style: TextStyle(
                        color: item.isExpiringSoon ? AppColors.warning : AppColors.onBackground.withOpacity(0.7),
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  String _stockLabel(String status) {
    return switch (status) {
      'out_of_stock' => 'Out of Stock',
      'critical' => 'Critical',
      'low' => 'Low',
      _ => 'Normal',
    };
  }

  String _expiryLabel(MedicationStock item) {
    final days = item.daysUntilExpiry;
    if (days == null) {
      return 'Expires ${_fmtDate(item.expirationDate!)}';
    }
    if (days < 0) {
      return 'Expired ${-days}d ago';
    }
    if (days == 0) {
      return 'Expires today';
    }
    return 'Expires in ${days}d (${_fmtDate(item.expirationDate!)})';
  }

  String _fmtDate(DateTime d) {
    return '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
  }
}

class _QuantityBar extends StatelessWidget {
  final int quantity;
  final int maximum;
  final Color color;

  const _QuantityBar({required this.quantity, required this.maximum, required this.color});

  @override
  Widget build(BuildContext context) {
    final max = maximum <= 0 ? 1 : maximum;
    final ratio = (quantity / max).clamp(0.0, 1.0);
    return ClipRRect(
      borderRadius: BorderRadius.circular(4),
      child: LinearProgressIndicator(
        value: ratio,
        minHeight: 6,
        backgroundColor: color.withOpacity(0.15),
        valueColor: AlwaysStoppedAnimation<Color>(color),
      ),
    );
  }
}

class _ErrorPanel extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;

  const _ErrorPanel({required this.message, required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Card(
      color: AppColors.errorBackground,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Row(
              children: [
                Icon(Icons.error_outline, color: AppColors.error),
                SizedBox(width: 8),
                Text(
                  'Could not load inventory',
                  style: TextStyle(color: AppColors.error, fontWeight: FontWeight.w600),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(message, style: const TextStyle(color: AppColors.error)),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('Retry'),
            ),
          ],
        ),
      ),
    );
  }
}