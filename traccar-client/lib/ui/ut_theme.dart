import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';

/// Motion tokens. One easing for everything that enters or responds to a press
/// (strong ease-out), short durations, and a single switch for reduced motion.
class UtMotion {
  UtMotion._();

  static const Curve out = Cubic(0.23, 1, 0.32, 1);
  static const Duration press = Duration(milliseconds: 140);
  static const Duration state = Duration(milliseconds: 220);
  static const Duration enter = Duration(milliseconds: 280);

  static bool reduced(BuildContext context) =>
      MediaQuery.maybeOf(context)?.disableAnimations ?? false;

  static Duration dur(BuildContext context, Duration d) =>
      reduced(context) ? Duration.zero : d;
}

/// Tone used for semaphore states. ok = on time / online, warn = delay,
/// bad = missed stop / offline / emergency, brand = informational.
enum UtTone { ok, warn, bad, brand, neutral }

/// Same palette as the Odoo dashboard and the live map, so the three
/// surfaces read as one product. Text colours (`*Ink`) are darker than the
/// fill colours so small labels keep at least 4.5:1 contrast.
@immutable
class UtColors extends ThemeExtension<UtColors> {
  const UtColors({
    required this.bg,
    required this.surface,
    required this.surfaceAlt,
    required this.border,
    required this.borderStrong,
    required this.ink,
    required this.inkMuted,
    required this.brand,
    required this.brandPress,
    required this.brandWeak,
    required this.onBrand,
    required this.ok,
    required this.okInk,
    required this.okWeak,
    required this.warnInk,
    required this.warnWeak,
    required this.badInk,
    required this.badWeak,
    required this.badSolid,
    required this.toast,
    required this.toastOk,
    required this.toastWarn,
    required this.toastBad,
  });

  final Color bg;
  final Color surface;
  final Color surfaceAlt;
  final Color border;
  final Color borderStrong;
  final Color ink;
  final Color inkMuted;
  final Color brand;
  final Color brandPress;
  final Color brandWeak;
  final Color onBrand;
  final Color ok;
  final Color okInk;
  final Color okWeak;
  final Color warnInk;
  final Color warnWeak;
  final Color badInk;
  final Color badWeak;
  final Color badSolid;
  final Color toast;
  final Color toastOk;
  final Color toastWarn;
  final Color toastBad;

  static const UtColors light = UtColors(
    bg: Color(0xFFF6F8FA),
    surface: Color(0xFFFFFFFF),
    surfaceAlt: Color(0xFFEEF2F6),
    border: Color(0xFFE3E8EE),
    borderStrong: Color(0xFFCDD5DF),
    ink: Color(0xFF16202C),
    inkMuted: Color(0xFF5B6B7C),
    brand: Color(0xFF1B4F9C),
    brandPress: Color(0xFF164285),
    brandWeak: Color(0xFFE6EEF9),
    onBrand: Color(0xFFFFFFFF),
    ok: Color(0xFF1E9E5A),
    okInk: Color(0xFF0F6B3A),
    okWeak: Color(0xFFE7F5EC),
    warnInk: Color(0xFF8A5A00),
    warnWeak: Color(0xFFFFF4D6),
    badInk: Color(0xFFB42318),
    badWeak: Color(0xFFFDECEA),
    badSolid: Color(0xFFC0332B),
    toast: Color(0xFF16202C),
    toastOk: Color(0xFF0F6B3A),
    toastWarn: Color(0xFF8A5A00),
    toastBad: Color(0xFFB42318),
  );

  static const UtColors dark = UtColors(
    bg: Color(0xFF0E141B),
    surface: Color(0xFF16202A),
    surfaceAlt: Color(0xFF1E2A36),
    border: Color(0xFF273543),
    borderStrong: Color(0xFF38485A),
    ink: Color(0xFFE8EDF3),
    inkMuted: Color(0xFF9DAABA),
    brand: Color(0xFF8DB8F2),
    brandPress: Color(0xFF6FA3EA),
    brandWeak: Color(0xFF1D2D44),
    onBrand: Color(0xFF0A1A30),
    ok: Color(0xFF4CC38A),
    okInk: Color(0xFF6FD6A3),
    okWeak: Color(0xFF14301F),
    warnInk: Color(0xFFF0C04E),
    warnWeak: Color(0xFF362B0C),
    badInk: Color(0xFFFF9A91),
    badWeak: Color(0xFF3A1B1A),
    badSolid: Color(0xFFD64545),
    toast: Color(0xFF2A3848),
    toastOk: Color(0xFF14663A),
    toastWarn: Color(0xFF7A5200),
    toastBad: Color(0xFFA32B22),
  );

  static UtColors of(BuildContext context) =>
      Theme.of(context).extension<UtColors>() ?? UtColors.light;

  /// Text/icon colour for a tone.
  Color toneInk(UtTone tone) => switch (tone) {
        UtTone.ok => okInk,
        UtTone.warn => warnInk,
        UtTone.bad => badInk,
        UtTone.brand => brand,
        UtTone.neutral => inkMuted,
      };

  /// Soft background for a tone.
  Color toneWeak(UtTone tone) => switch (tone) {
        UtTone.ok => okWeak,
        UtTone.warn => warnWeak,
        UtTone.bad => badWeak,
        UtTone.brand => brandWeak,
        UtTone.neutral => surfaceAlt,
      };

  /// Solid background for snackbars (white text always passes on these).
  Color toneToast(UtTone tone) => switch (tone) {
        UtTone.ok => toastOk,
        UtTone.warn => toastWarn,
        UtTone.bad => toastBad,
        UtTone.brand => toast,
        UtTone.neutral => toast,
      };

  @override
  UtColors copyWith() => this;

  @override
  UtColors lerp(ThemeExtension<UtColors>? other, double t) {
    if (other is! UtColors) return this;
    return t < 0.5 ? this : other;
  }
}

/// Text styles that need tabular figures (times, plates, counters).
class UtText {
  UtText._();

  static const List<FontFeature> tabular = [FontFeature.tabularFigures()];

  static TextStyle mono(Color color, {double size = 14, FontWeight weight = FontWeight.w600}) =>
      TextStyle(
        fontFamily: 'monospace',
        fontSize: size,
        fontWeight: weight,
        color: color,
        fontFeatures: tabular,
      );

  static TextStyle figures(Color color, {double size = 14, FontWeight weight = FontWeight.w600}) =>
      TextStyle(
        fontSize: size,
        fontWeight: weight,
        color: color,
        fontFeatures: tabular,
      );
}

class UtTheme {
  UtTheme._();

  static ThemeData light() => _build(Brightness.light, UtColors.light);
  static ThemeData dark() => _build(Brightness.dark, UtColors.dark);

  static ThemeData _build(Brightness brightness, UtColors c) {
    final isLight = brightness == Brightness.light;
    final scheme = ColorScheme.fromSeed(
      seedColor: const Color(0xFF1B4F9C),
      brightness: brightness,
    ).copyWith(
      primary: c.brand,
      onPrimary: c.onBrand,
      primaryContainer: c.brandWeak,
      onPrimaryContainer: c.brand,
      surface: c.surface,
      onSurface: c.ink,
      onSurfaceVariant: c.inkMuted,
      surfaceContainerHighest: c.surfaceAlt,
      outline: c.borderStrong,
      outlineVariant: c.border,
      error: c.badInk,
      onError: isLight ? Colors.white : const Color(0xFF3A0B07),
      errorContainer: c.badWeak,
      onErrorContainer: c.badInk,
    );

    final inputBorder = OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: BorderSide(color: c.borderStrong),
    );

    return ThemeData(
      useMaterial3: true,
      brightness: brightness,
      colorScheme: scheme,
      scaffoldBackgroundColor: c.bg,
      canvasColor: c.surface,
      extensions: <ThemeExtension<dynamic>>[c],
      appBarTheme: AppBarTheme(
        backgroundColor: c.surface,
        foregroundColor: c.ink,
        elevation: 0,
        scrolledUnderElevation: 0,
        surfaceTintColor: Colors.transparent,
        centerTitle: false,
        shape: Border(bottom: BorderSide(color: c.border)),
        titleTextStyle: TextStyle(
          color: c.ink,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        color: c.surface,
        surfaceTintColor: Colors.transparent,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: c.border),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: c.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
        titleTextStyle: TextStyle(
          color: c.ink,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: c.toast,
        contentTextStyle: const TextStyle(color: Colors.white, fontSize: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      dividerTheme: DividerThemeData(color: c.border, thickness: 1, space: 1),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: c.surface,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        border: inputBorder,
        enabledBorder: inputBorder,
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: c.brand, width: 2),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: c.badInk),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(color: c.badInk, width: 2),
        ),
        labelStyle: TextStyle(color: c.inkMuted),
        helperStyle: TextStyle(color: c.inkMuted),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(0, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(0, 48),
          foregroundColor: c.ink,
          side: BorderSide(color: c.borderStrong),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          minimumSize: const Size(0, 44),
          foregroundColor: c.brand,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
          textStyle: const TextStyle(fontWeight: FontWeight.w700),
        ),
      ),
      listTileTheme: ListTileThemeData(
        iconColor: c.inkMuted,
        textColor: c.ink,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16),
        minVerticalPadding: 10,
      ),
      switchTheme: SwitchThemeData(
        thumbColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected) ? c.onBrand : c.inkMuted,
        ),
        trackColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected) ? c.brand : c.surfaceAlt,
        ),
        trackOutlineColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.selected) ? c.brand : c.borderStrong,
        ),
      ),
      progressIndicatorTheme: ProgressIndicatorThemeData(color: c.brand),
      tooltipTheme: TooltipThemeData(
        decoration: BoxDecoration(
          color: c.toast,
          borderRadius: BorderRadius.circular(8),
        ),
        textStyle: const TextStyle(color: Colors.white, fontSize: 12),
      ),
    );
  }
}
