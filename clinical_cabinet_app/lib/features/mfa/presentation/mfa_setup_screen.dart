/// TOTP MFA setup workflow screens.
///
/// The clinical interface is a thin layer over the TOTP API the backend
/// now exposes (`/auth/mfa/setup`, `/auth/mfa/confirm`, `/auth/mfa/disable`).
/// On first launch, users who haven't enabled MFA yet are routed here so
/// we never ship a clinical app that silently trusts a stolen password.

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_colors.dart';
import '../auth/presentation/providers.dart';
import 'providers.dart';

class MfaSetupScreen extends ConsumerStatefulWidget {
  const MfaSetupScreen({super.key});

  @override
  ConsumerState<MfaSetupScreen> createState() => _MfaSetupScreenState();
}

class _MfaSetupScreenState extends ConsumerState<MfaSetupScreen> {
  final _passwordController = TextEditingController();
  final _codeController = TextEditingController();
  int _step = 0; // 0 = password, 1 = confirm code
  bool _busy = false;
  String? _errorMessage;
  MfaSetupPayload? _payload;

  @override
  void dispose() {
    _passwordController.dispose();
    _codeController.dispose();
    super.dispose();
  }

  Future<void> _beginSetup() async {
    if (_passwordController.text.isEmpty) {
      setState(() => _errorMessage = 'Password is required');
      return;
    }
    setState(() {
      _busy = true;
      _errorMessage = null;
    });

    try {
      final repo = ref.read(mfaRepositoryProvider);
      final payload = await repo.setup(password: _passwordController.text);
      setState(() {
        _payload = payload;
        _step = 1;
      });
    } catch (e) {
      setState(() => _errorMessage = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _confirm() async {
    final code = _codeController.text.trim();
    if (code.length < 6) {
      setState(() => _errorMessage = 'Enter the 6-digit code from your authenticator');
      return;
    }
    setState(() {
      _busy = true;
      _errorMessage = null;
    });
    try {
      final repo = ref.read(mfaRepositoryProvider);
      await repo.confirm(code: code);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          backgroundColor: AppColors.success,
          content: Text('MFA enabled successfully'),
        ),
      );
      Navigator.of(context).pop(true);
    } catch (e) {
      setState(() => _errorMessage = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Set Up Two-Factor Authentication')),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: _step == 0 ? _buildPasswordStep() : _buildConfirmStep(),
        ),
      ),
    );
  }

  Widget _buildPasswordStep() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Icon(Icons.shield_outlined, size: 64, color: AppColors.primary),
        const SizedBox(height: 16),
        Text(
          'Confirm your password',
          style: Theme.of(context).textTheme.headlineSmall,
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 8),
        Text(
          'For your protection we ask you to re-enter your password before '
          'issuing a new authenticator secret.',
          style: Theme.of(context).textTheme.bodyMedium,
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 32),
        TextField(
          controller: _passwordController,
          obscureText: true,
          decoration: const InputDecoration(
            labelText: 'Password',
            prefixIcon: Icon(Icons.lock_outline),
          ),
        ),
        const SizedBox(height: 16),
        if (_errorMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _errorMessage!,
              style: const TextStyle(color: AppColors.error),
            ),
          ),
        ElevatedButton(
          onPressed: _busy ? null : _beginSetup,
          child: _busy
              ? const SizedBox(
                  height: 18,
                  width: 18,
                  child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                )
              : const Text('Continue'),
        ),
      ],
    );
  }

  Widget _buildConfirmStep() {
    final payload = _payload!;
    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Icon(Icons.qr_code_2, size: 64, color: AppColors.primary),
          const SizedBox(height: 16),
          Text(
            'Scan this secret in your authenticator',
            style: Theme.of(context).textTheme.titleMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 12),
          _SecretTile(secret: payload.secret, provisioningUri: payload.provisioningUri),
          const SizedBox(height: 24),
          Text(
            'Backup codes (store these securely - shown only once):',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: 8),
          _BackupCodesList(codes: payload.backupCodes),
          const SizedBox(height: 24),
          Text(
            'Enter the 6-digit code shown in your authenticator app to confirm.',
            style: Theme.of(context).textTheme.bodyMedium,
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _codeController,
            keyboardType: TextInputType.number,
            inputFormatters: [
              FilteringTextInputFormatter.digitsOnly,
              LengthLimitingTextInputFormatter(6),
            ],
            decoration: const InputDecoration(
              labelText: '6-digit code',
              prefixIcon: Icon(Icons.pin_outlined),
            ),
          ),
          const SizedBox(height: 16),
          if (_errorMessage != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(
                _errorMessage!,
                style: const TextStyle(color: AppColors.error),
              ),
            ),
          ElevatedButton(
            onPressed: _busy ? null : _confirm,
            child: _busy
                ? const SizedBox(
                    height: 18,
                    width: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  )
                : const Text('Enable MFA'),
          ),
        ],
      ),
    );
  }
}

class _SecretTile extends StatelessWidget {
  final String secret;
  final String provisioningUri;

  const _SecretTile({required this.secret, required this.provisioningUri});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SelectableText(
              secret,
              style: const TextStyle(fontFamily: 'monospace', fontSize: 16),
            ),
            const SizedBox(height: 8),
            Text(
              'URI: $provisioningUri',
              style: Theme.of(context).textTheme.bodySmall,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),
          ],
        ),
      ),
    );
  }
}

class _BackupCodesList extends StatelessWidget {
  final List<String> codes;

  const _BackupCodesList({required this.codes});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: codes
              .map(
                (c) => Padding(
                  padding: const EdgeInsets.symmetric(vertical: 2),
                  child: SelectableText(
                    c,
                    style: const TextStyle(fontFamily: 'monospace'),
                  ),
                ),
              )
              .toList(),
        ),
      ),
    );
  }
}