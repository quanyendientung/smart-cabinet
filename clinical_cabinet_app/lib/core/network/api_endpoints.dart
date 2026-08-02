/// API endpoint definitions.
class ApiEndpoints {
  ApiEndpoints._();

  static const String apiV1 = '/api/v1';

  // Authentication
  static const String login = '$apiV1/auth/login';
  static const String nurseLogin = '$apiV1/auth/nurse';
  static const String refresh = '$apiV1/auth/refresh';
  static const String logout = '$apiV1/auth/logout';

  // Inventory
  static const String inventory = '$apiV1/inventory';
  static String inventoryItem(String id) => '$inventory/$id';

  // Dispense
  static const String dispense = '$apiV1/dispense';
  static String dispenseEvent(String id) => '$dispense/events/$id';

  // Cabinet Status
  static const String cabinets = '$apiV1/cabinets';
  static String cabinetStatus(String id) => '$cabinets/$id/status';
}
