import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:traccar_client/password_service.dart';
import 'package:traccar_client/qr_code_screen.dart';

import 'geolocation_service.dart';
import 'l10n/app_localizations.dart';
import 'preferences.dart';
import 'ui/ut_theme.dart';
import 'ui/ut_toast.dart';
import 'ui/ut_widgets.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  bool advanced = false;

  String _getAccuracyLabel(String? key) {
    return switch (key) {
      'highest' => AppLocalizations.of(context)!.highestAccuracyLabel,
      'high' => AppLocalizations.of(context)!.highAccuracyLabel,
      'low' => AppLocalizations.of(context)!.lowAccuracyLabel,
      _ => AppLocalizations.of(context)!.mediumAccuracyLabel,
    };
  }

  Future<void> _editSetting(String title, String key, bool isInt) async {
    final initialValue = isInt
        ? Preferences.instance.getInt(key)?.toString() ?? '0'
        : Preferences.instance.getString(key) ?? '';

    final controller = TextEditingController(text: initialValue);
    final errorMessage = AppLocalizations.of(context)!.invalidValue;

    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        title: Text(title),
        content: TextField(
          controller: controller,
          autofocus: true,
          keyboardType: isInt ? TextInputType.number : TextInputType.text,
          inputFormatters: isInt ? [FilteringTextInputFormatter.digitsOnly] : [],
        ),
        actions: [
          if (key == Preferences.url)
            TextButton(
              onPressed: () => controller.text = Preferences.defaultUrl,
              child: const Text('Servidor por defecto'),
            ),
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(AppLocalizations.of(context)!.cancelButton),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, controller.text),
            child: Text(AppLocalizations.of(context)!.saveButton),
          ),
        ],
      ),
    );

    if (result != null && result.isNotEmpty) {
      if (key == Preferences.url) {
        final uri = Uri.tryParse(result);
        if (uri == null || uri.host.isEmpty || !(uri.scheme == 'http' || uri.scheme == 'https')) {
          UtToast.show(errorMessage, tone: UtTone.bad);
          return;
        }
      }
      if (isInt) {
        int? intValue = int.tryParse(result);
        if (intValue != null) {
          if (key == Preferences.heartbeat && intValue > 0 && intValue < 60) {
            intValue = 60; // minimum heartbeat is 60 seconds
          }
          await Preferences.instance.setInt(key, intValue);
        }
      } else {
        await Preferences.instance.setString(key, result);
      }
      await GeolocationService.tracker.setConfig(Preferences.buildConfig());
      setState(() {});
    }
  }

  Future<void> _changePassword() async {
    final controller = TextEditingController();
    final result = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        content: TextField(
          controller: controller,
          autofocus: true,
          decoration: InputDecoration(labelText: AppLocalizations.of(context)!.passwordLabel),
          obscureText: true,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(AppLocalizations.of(context)!.cancelButton),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(AppLocalizations.of(context)!.saveButton),
          ),
        ],
      ),
    );
    if (result == true) {
      await PasswordService.setPassword(controller.text);
    }
  }

  Widget _buildRow(String title, String key, bool isInt, {bool mono = false}) {
    final c = UtColors.of(context);
    String? value;
    if (isInt) {
      final intValue = Preferences.instance.getInt(key);
      if (intValue != null && intValue > 0) {
        value = intValue.toString();
      } else {
        value = AppLocalizations.of(context)!.disabledValue;
      }
    } else {
      value = Preferences.instance.getString(key);
    }
    return _SettingRow(
      title: title,
      value: value ?? '',
      mono: mono,
      onTap: () => _editSetting(title, key, isInt),
      trailing: Icon(Icons.chevron_right_rounded, color: c.inkMuted),
    );
  }

  Widget _buildAccuracyRow() {
    final c = UtColors.of(context);
    final accuracyOptions = ['highest', 'high', 'medium', 'low'];
    return _SettingRow(
      title: AppLocalizations.of(context)!.accuracyLabel,
      value: _getAccuracyLabel(Preferences.instance.getString(Preferences.accuracy)),
      trailing: Icon(Icons.chevron_right_rounded, color: c.inkMuted),
      onTap: () async {
        final selectedAccuracy = await showDialog<String>(
          context: context,
          builder: (context) => SimpleDialog(
            title: Text(AppLocalizations.of(context)!.accuracyLabel),
            children: accuracyOptions
                .map((option) => SimpleDialogOption(
                      child: Text(_getAccuracyLabel(option)),
                      onPressed: () => Navigator.pop(context, option),
                    ))
                .toList(),
          ),
        );
        if (selectedAccuracy != null) {
          await Preferences.instance.setString(Preferences.accuracy, selectedAccuracy);
          await GeolocationService.tracker.setConfig(Preferences.buildConfig());
          setState(() {});
        }
      },
    );
  }

  Widget _buildSwitch({
    required String title,
    String? subtitle,
    required bool value,
    required ValueChanged<bool> onChanged,
  }) {
    return SwitchListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 2),
      title: Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
      subtitle: subtitle == null ? null : Text(subtitle),
      value: value,
      onChanged: onChanged,
    );
  }

  Widget _buildPrefSwitch(String title, String key, bool fallback) {
    return _buildSwitch(
      title: title,
      value: Preferences.instance.getBool(key) ?? fallback,
      onChanged: (value) async {
        await Preferences.instance.setBool(key, value);
        await GeolocationService.tracker.setConfig(Preferences.buildConfig());
        setState(() {});
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final isHighestAccuracy = Preferences.instance.getString(Preferences.accuracy) == 'highest';
    final distance = Preferences.instance.getInt(Preferences.distance);

    final sections = <Widget>[
      UtGroup(
        title: 'Conexión',
        children: [
          _buildRow(l10n.idLabel, Preferences.id, false, mono: true),
          _buildRow(l10n.urlLabel, Preferences.url, false, mono: true),
          _buildSwitch(
            title: 'Iniciar rastreo automáticamente',
            subtitle: 'Empieza a transmitir al abrir la aplicación',
            value: Preferences.instance.getBool(Preferences.autoStart) ?? true,
            onChanged: (value) async {
              await Preferences.instance.setBool(Preferences.autoStart, value);
              setState(() {});
            },
          ),
        ],
      ),
      UtGroup(
        title: 'Ubicación',
        children: [
          _buildAccuracyRow(),
          _buildRow(l10n.distanceLabel, Preferences.distance, true),
          if (isHighestAccuracy || Platform.isAndroid && distance == 0)
            _buildRow(l10n.intervalLabel, Preferences.interval, true),
          if (isHighestAccuracy) _buildRow(l10n.angleLabel, Preferences.angle, true),
          _buildRow(l10n.heartbeatLabel, Preferences.heartbeat, true),
        ],
      ),
      UtGroup(
        title: 'Avanzado',
        children: [
          _buildSwitch(
            title: l10n.advancedLabel,
            value: advanced,
            onChanged: (value) => setState(() => advanced = value),
          ),
          if (advanced) _buildPrefSwitch(l10n.bufferLabel, Preferences.buffer, true),
          if (advanced && Platform.isAndroid)
            _buildPrefSwitch(l10n.wakelockLabel, Preferences.wakelock, false),
          if (advanced) _buildPrefSwitch(l10n.stopDetectionLabel, Preferences.stopDetection, true),
          if (advanced && Platform.isAndroid)
            _buildPrefSwitch(
              l10n.preferPlatformProvidersLabel,
              Preferences.preferPlatformProviders,
              false,
            ),
          if (advanced)
            _SettingRow(
              title: l10n.passwordLabel,
              value: '',
              onTap: _changePassword,
              trailing: Icon(Icons.chevron_right_rounded, color: UtColors.of(context).inkMuted),
            ),
        ],
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.settingsTitle),
        actions: [
          IconButton(
            tooltip: 'Escanear código QR',
            icon: const Icon(Icons.qr_code_scanner_rounded),
            onPressed: () async {
              await Navigator.push(context, MaterialPageRoute(builder: (_) => const QrCodeScreen()));
              if (mounted) setState(() {});
            },
          ),
        ],
      ),
      body: SafeArea(
        top: false,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
          children: [
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: Column(
                  children: [
                    for (var i = 0; i < sections.length; i++) ...[
                      if (i > 0) const SizedBox(height: 20),
                      sections[i],
                    ],
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SettingRow extends StatelessWidget {
  const _SettingRow({
    required this.title,
    required this.value,
    required this.onTap,
    this.trailing,
    this.mono = false,
  });

  final String title;
  final String value;
  final VoidCallback onTap;
  final Widget? trailing;
  final bool mono;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return InkWell(
      onTap: onTap,
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 56),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: TextStyle(color: c.ink, fontSize: 15, fontWeight: FontWeight.w600),
                    ),
                    if (value.isNotEmpty) ...[
                      const SizedBox(height: 2),
                      Text(
                        value,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: mono
                            ? UtText.mono(c.inkMuted, size: 13, weight: FontWeight.w500)
                            : UtText.figures(c.inkMuted, size: 13, weight: FontWeight.w500),
                      ),
                    ],
                  ],
                ),
              ),
              if (trailing != null) trailing!,
            ],
          ),
        ),
      ),
    );
  }
}
