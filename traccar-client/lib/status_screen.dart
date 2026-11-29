import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:share_plus/share_plus.dart';
import 'package:traccar_client_sdk/traccar_client_sdk.dart';

import 'geolocation_service.dart';
import 'l10n/app_localizations.dart';
import 'ui/ut_theme.dart';

class StatusScreen extends StatefulWidget {
  const StatusScreen({super.key});

  @override
  State<StatusScreen> createState() => _StatusScreenState();
}

class _StatusScreenState extends State<StatusScreen> {
  static final _displayFormat = DateFormat('HH:mm:ss');
  static final _fullFormat = DateFormat('yyyy-MM-dd HH:mm:ss');

  List<LogEntry> _logs = const [];
  Timer? _refreshTimer;

  @override
  void initState() {
    super.initState();
    _refreshLogs();
    _refreshTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      if (WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed) {
        _refreshLogs();
      }
    });
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  Future<void> _refreshLogs() async {
    final logs = await GeolocationService.tracker.getLogs();
    if (!mounted) return;
    setState(() {
      _logs = logs.reversed.toList(growable: false);
    });
  }

  Future<void> _shareLogs() async {
    if (_logs.isEmpty) return;
    final text = _logs.reversed.map((entry) {
      final t = DateTime.fromMillisecondsSinceEpoch(entry.time);
      return '${_fullFormat.format(t)} ${entry.message}';
    }).join('\n');
    final box = context.findRenderObject() as RenderBox;
    await SharePlus.instance.share(ShareParams(
      files: [XFile.fromData(utf8.encode(text), mimeType: 'text/plain')],
      fileNameOverrides: const ['logs.txt'],
      sharePositionOrigin: box.localToGlobal(Offset.zero) & box.size,
    ));
  }

  Future<void> _clearLogs() async {
    await GeolocationService.tracker.clearLogs();
    if (!mounted) return;
    setState(() => _logs = const []);
  }

  /// Highlights lines that look like failures so the driver (or the
  /// coordinator on the phone) can spot them without reading everything.
  bool _looksLikeError(String message) {
    final m = message.toLowerCase();
    return m.contains('error') || m.contains('fail') || m.contains('exception') || m.contains('denied');
  }

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(AppLocalizations.of(context)!.statusTitle),
        actions: [
          IconButton(
            tooltip: 'Actualizar',
            icon: const Icon(Icons.refresh_rounded),
            onPressed: _refreshLogs,
          ),
          IconButton(
            tooltip: 'Compartir registros',
            icon: const Icon(Icons.ios_share_rounded),
            onPressed: _shareLogs,
          ),
          IconButton(
            tooltip: 'Borrar registros',
            icon: const Icon(Icons.delete_outline_rounded),
            onPressed: _clearLogs,
          ),
        ],
      ),
      body: _logs.isEmpty
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.receipt_long_rounded, size: 40, color: c.borderStrong),
                    const SizedBox(height: 12),
                    Text(
                      'Sin registros todavía',
                      style: TextStyle(color: c.ink, fontSize: 16, fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Aquí aparecerán los envíos de posición y los errores.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: c.inkMuted, fontSize: 13),
                    ),
                  ],
                ),
              ),
            )
          : ListView.builder(
              reverse: true,
              padding: const EdgeInsets.symmetric(vertical: 8),
              itemCount: _logs.length,
              itemBuilder: (_, index) {
                final entry = _logs[index];
                final t = DateTime.fromMillisecondsSinceEpoch(entry.time);
                final isError = _looksLikeError(entry.message);
                return Container(
                  color: isError ? c.badWeak : null,
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 5),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _displayFormat.format(t),
                        style: UtText.mono(c.inkMuted, size: 12, weight: FontWeight.w500),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          entry.message,
                          style: UtText.mono(
                            isError ? c.badInk : c.ink,
                            size: 12,
                            weight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
    );
  }
}
