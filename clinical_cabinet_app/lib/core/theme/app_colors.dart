import 'package:flutter/material.dart';

/// Clinical-grade color palette for Smart Cabinet application.
///
/// Designed for healthcare environments with accessibility considerations:
/// - High contrast ratios (WCAG AA compliant)
/// - Color-blind friendly palette
/// - Clear visual hierarchy
class AppColors {
  AppColors._();

  // Primary - Clinical Blue
  static const Color primary = Color(0xFF005A9C);
  static const Color primaryLight = Color(0xFF4D8DC4);
  static const Color primaryDark = Color(0xFF003366);

  // Secondary - Medical Teal
  static const Color secondary = Color(0xFF00857C);
  static const Color secondaryLight = Color(0xFF4DB6AC);
  static const Color secondaryDark = Color(0xFF005D57);

  // Accent - Alert Orange (for warnings/actions)
  static const Color accent = Color(0xFFFF8C00);

  // Semantic Colors
  static const Color success = Color(0xFF2E7D32);
  static const Color warning = Color(0xFFF57C00);
  static const Color error = Color(0xFFC62828);
  static const Color info = Color(0xFF1976D2);

  // Neutrals
  static const Color background = Color(0xFFF5F7FA);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color onPrimary = Color(0xFFFFFFFF);
  static const Color onSecondary = Color(0xFFFFFFFF);
  static const Color onBackground = Color(0xFF1A1A2E);
  static const Color onSurface = Color(0xFF1A1A2E);
  static const Color outline = Color(0xFFBDBDBD);
  static const Color divider = Color(0xFFE0E0E0);

  // Status-specific backgrounds (light variants)
  static const Color successBackground = Color(0xFFE8F5E9);
  static const Color warningBackground = Color(0xFFFFF3E0);
  static const Color errorBackground = Color(0xFFFFEBEE);
  static const Color infoBackground = Color(0xFFE3F2FD);
}
