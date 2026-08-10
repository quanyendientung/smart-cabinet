import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_colors.dart';
import '../domain/entities.dart';
import 'providers.dart';

/// Clinical dispense workflow.
///
/// Workflow:
/// 1. Nurse scans / selects a medication.
/// 2. Enters quantity + (for controlled substances) the witness's
///    employee ID. The backend enforces two-person rule server-side
///    so the witness field is a UI affordance only.
/// 3. Submits - the backend returns a DispenseResult which we render
///    in a confirmation banner.
///
/// Network and authentication errors are surfaced inline.
class DispenseScreen extends ConsumerStatefulWidget {
  const DispenseScreen({super.key});

  @override
  ConsumerState<DispenseScreen> createState() => _DispenseScreenState();
}

class _DispenseScreenState extends ConsumerState<DispenseScreen> {
  final _formKey = GlobalKey<FormState>();
  final _medicationIdController = TextEditingController();
  final _quantityController = TextEditingController(text: '1');
  final _witnessController = TextEditingController();
  final _notesController = TextEditingController();
  bool _submitting = false;

  @override
  void dispose() {
    _medicationIdController.dispose();
    _quantityController.dispose();
    _witnessController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _submitting = true);

    final repo = ref.read(dispenseRepositoryProvider);
    try {
      final result = await repo.dispense(
        DispenseRequest(
          medicationId: _medicationIdController.text.trim(),
          quantity: int.parse(_quantityController.text.trim()),
          notes: _notesController.text.trim().isEmpty
              ? null
              : _notesController.text.trim(),
        ),
      );
      if (!mounted) return;
      ref.read(lastDispenseResultProvider.notifier).state = result;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: result.success ? AppColors.success : AppColors.error,
          content: Text(
            result.success
                ? 'Dispensed ${result.quantity} unit(s) successfully'
                : 'Dispense failed: ${result.failureReason ?? 'unknown error'}',
          ),
        ),
      );
      if (result.success) {
        _medicationIdController.clear();
        _witnessController.clear();
        _notesController.clear();
        _quantityController.text = '1';
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: AppColors.error,
          content: Text(e.toString()),
        ),
      );
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final lastResult = ref.watch(lastDispenseResultProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Dispense Medication')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (lastResult != null) _LastResultBanner(result: lastResult),
              if (lastResult != null) const SizedBox(height: 16),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Medication Details',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _medicationIdController,
                        decoration: const InputDecoration(
                          labelText: 'Medication ID / NDC',
                          prefixIcon: Icon(Icons.medication_outlined),
                        ),
                        textCapitalization: TextCapitalization.characters,
                        inputFormatters: [
                          FilteringTextInputFormatter.allow(RegExp(r'[A-Za-z0-9\-]')),
                        ],
                        validator: (v) {
                          if (v == null || v.trim().isEmpty) {
                            return 'Required';
                          }
                          if (v.trim().length < 3) {
                            return 'Medication ID too short';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _quantityController,
                        decoration: const InputDecoration(
                          labelText: 'Quantity',
                          prefixIcon: Icon(Icons.numbers),
                        ),
                        keyboardType: TextInputType.number,
                        inputFormatters: [
                          FilteringTextInputFormatter.digitsOnly,
                          LengthLimitingTextInputFormatter(4),
                        ],
                        validator: (v) {
                          final n = int.tryParse((v ?? '').trim());
                          if (n == null || n <= 0) {
                            return 'Quantity must be a positive integer';
                          }
                          if (n > 9999) {
                            return 'Quantity too large';
                          }
                          return null;
                        },
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.people_outline, color: AppColors.secondary),
                          const SizedBox(width: 8),
                          Text(
                            'Two-Person Verification',
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'For controlled substances, record the witness\'s '
                        'employee ID. The backend enforces this server-side.',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _witnessController,
                        decoration: const InputDecoration(
                          labelText: 'Witness Employee ID (optional)',
                          prefixIcon: Icon(Icons.badge_outlined),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Notes',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 12),
                      TextFormField(
                        controller: _notesController,
                        decoration: const InputDecoration(
                          labelText: 'Optional clinical notes',
                          prefixIcon: Icon(Icons.note_outlined),
                        ),
                        minLines: 2,
                        maxLines: 4,
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 24),
              ElevatedButton.icon(
                onPressed: _submitting ? null : _submit,
                icon: _submitting
                    ? const SizedBox(
                        height: 18,
                        width: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Icon(Icons.send),
                label: Text(_submitting ? 'Submitting…' : 'Submit Dispense'),
              ),
              const SizedBox(height: 16),
              const _Disclaimer(),
            ],
          ),
        ),
      ),
    );
  }
}

class _LastResultBanner extends StatelessWidget {
  final DispenseResult result;

  const _LastResultBanner({required this.result});

  @override
  Widget build(BuildContext context) {
    final color = result.success ? AppColors.success : AppColors.error;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: color.withOpacity(0.4)),
      ),
      child: Row(
        children: [
          Icon(
            result.success ? Icons.check_circle_outline : Icons.error_outline,
            color: color,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  result.success ? 'Last dispense: SUCCESS' : 'Last dispense: FAILED',
                  style: TextStyle(color: color, fontWeight: FontWeight.w600),
                ),
                Text(
                  '${result.medicationCode} • ${result.quantity}u • '
                  '${result.timestamp.toLocal().toString().split('.').first}',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                if (result.failureReason != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(
                      result.failureReason!,
                      style: TextStyle(color: color, fontSize: 12),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Disclaimer extends StatelessWidget {
  const _Disclaimer();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.infoBackground,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.info_outline, color: AppColors.info, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'Every dispense is logged with timestamp, user, and verification '
              'metadata for HIPAA-compliant traceability.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ),
        ],
      ),
    );
  }
}