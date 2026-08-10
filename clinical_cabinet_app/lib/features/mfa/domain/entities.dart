/// Wire-format object returned by the backend ``/auth/mfa/setup`` endpoint.

class MfaSetupPayload {
  final String secret;
  final String provisioningUri;
  final List<String> backupCodes;

  const MfaSetupPayload({
    required this.secret,
    required this.provisioningUri,
    required this.backupCodes,
  });

  factory MfaSetupPayload.fromJson(Map<String, dynamic> json) {
    final raw = json['backup_codes'];
    final codes = raw is List
        ? raw.map((e) => e.toString()).toList()
        : const <String>[];
    return MfaSetupPayload(
      secret: (json['secret'] ?? '').toString(),
      provisioningUri: (json['provisioning_uri'] ?? '').toString(),
      backupCodes: codes,
    );
  }
}