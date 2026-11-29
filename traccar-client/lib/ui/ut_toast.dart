import 'package:flutter/material.dart';
import 'package:traccar_client/main.dart' show messengerKey, navigatorKey;

import 'ut_theme.dart';

/// One place for every message shown to the driver. Replaces the ad-hoc
/// snackbars (emoji, mixed colours): same shape, same icon per tone, and a new
/// message replaces the previous one instead of queueing behind it.
class UtToast {
  UtToast._();

  static IconData _icon(UtTone tone) => switch (tone) {
        UtTone.ok => Icons.check_circle_outline_rounded,
        UtTone.warn => Icons.warning_amber_rounded,
        UtTone.bad => Icons.error_outline_rounded,
        UtTone.brand => Icons.info_outline_rounded,
        UtTone.neutral => Icons.info_outline_rounded,
      };

  static void show(
    String message, {
    UtTone tone = UtTone.neutral,
    Duration duration = const Duration(seconds: 3),
  }) {
    final messenger = messengerKey.currentState;
    if (messenger == null) return;
    final context = navigatorKey.currentContext;
    final colors = context == null ? UtColors.light : UtColors.of(context);
    messenger
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          backgroundColor: colors.toneToast(tone),
          duration: duration,
          margin: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          content: Row(
            children: [
              Icon(_icon(tone), color: Colors.white, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  message,
                  style: const TextStyle(color: Colors.white, fontSize: 14, height: 1.3),
                ),
              ),
            ],
          ),
        ),
      );
  }
}
