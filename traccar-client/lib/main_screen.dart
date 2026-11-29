import 'dart:async';
import 'dart:developer' as developer;
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:traccar_client/password_service.dart';
import 'package:traccar_client/preferences.dart';

import 'driver_login_screen.dart';
import 'geolocation_service.dart';
import 'l10n/app_localizations.dart';
import 'settings_screen.dart';
import 'status_screen.dart';
import 'ui/ut_theme.dart';
import 'ui/ut_toast.dart';
import 'ui/ut_widgets.dart';

class MainScreen extends StatefulWidget {
  const MainScreen({super.key});

  @override
  State<MainScreen> createState() => MainScreenState();
}

class MainScreenState extends State<MainScreen> with WidgetsBindingObserver {
  bool trackingEnabled = false;
  bool checkingServer = false;
  bool? serverReachable;
  String? serverResponseTime;
  DateTime? lastPositionSent;
  Timer? _realtimeStreamTimer;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _refreshState();

    WidgetsBinding.instance.addPostFrameCallback((_) async {
      await _checkServerConnection(showFeedback: false);
      await _autoStartTrackingIfEnabled();
    });
  }

  void _startRealtimeStreamTimer() {
    _realtimeStreamTimer?.cancel();
    _realtimeStreamTimer = Timer.periodic(const Duration(seconds: 5), (_) async {
      if (trackingEnabled && mounted) {
        try {
          await GeolocationService.tracker.requestPosition();
          if (mounted) {
            setState(() {
              lastPositionSent = DateTime.now();
            });
          }
        } catch (_) {}
      }
    });
  }

  void _stopRealtimeStreamTimer() {
    _realtimeStreamTimer?.cancel();
    _realtimeStreamTimer = null;
  }

  @override
  void dispose() {
    _stopRealtimeStreamTimer();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refreshState();
      _checkServerConnection(showFeedback: false);
    }
  }

  Future<void> _refreshState() async {
    final tracking = await GeolocationService.tracker.isTracking();
    if (!mounted) return;
    setState(() {
      trackingEnabled = tracking;
    });
    if (tracking) {
      if (_realtimeStreamTimer == null) {
        _startRealtimeStreamTimer();
      }
    } else {
      _stopRealtimeStreamTimer();
    }
  }

  void refresh() {
    _refreshState();
    _checkServerConnection(showFeedback: false);
  }

  Future<void> _autoStartTrackingIfEnabled() async {
    final autoStart = Preferences.instance.getBool(Preferences.autoStart) ?? true;
    if (!autoStart) return;

    try {
      final isCurrentlyTracking = await GeolocationService.tracker.isTracking();
      if (!isCurrentlyTracking && mounted) {
        await GeolocationService.tracker.start();
        if (mounted) {
          setState(() => trackingEnabled = true);
        }
      }
    } on PlatformException catch (e) {
      developer.log('Auto-start skipped or permissions required: ${e.message}');
    }
  }

  Future<void> _checkServerConnection({bool showFeedback = true}) async {
    if (!mounted) return;
    setState(() => checkingServer = true);

    final currentUrl = Preferences.instance.getString(Preferences.url) ?? Preferences.defaultUrl;
    bool reachable = false;
    final stopwatch = Stopwatch()..start();
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 4);

    try {
      final uri = Uri.parse(currentUrl);
      final request = await client.getUrl(uri);
      final response = await request.close();
      stopwatch.stop();
      // Any HTTP response means port 5055 is listening and reachable
      reachable = (response.statusCode >= 200 && response.statusCode < 500);
    } catch (e) {
      reachable = false;
    } finally {
      client.close(force: true);
    }

    if (!mounted) return;
    setState(() {
      checkingServer = false;
      serverReachable = reachable;
      serverResponseTime = reachable ? '${stopwatch.elapsedMilliseconds} ms' : null;
    });

    if (showFeedback && mounted) {
      if (reachable) {
        UtToast.show(
          'Conexión exitosa a $currentUrl ($serverResponseTime)',
          tone: UtTone.ok,
          duration: const Duration(seconds: 4),
        );
      } else {
        UtToast.show(
          'No se pudo conectar a $currentUrl. Revisa tu VPN Tailscale o el servidor.',
          tone: UtTone.bad,
          duration: const Duration(seconds: 4),
        );
      }
    }
  }

  Future<void> _toggleTracking(bool value) async {
    if (await PasswordService.authenticate(context) && mounted) {
      if (value) {
        developer.log('tracking_toggle_start');
        var started = false;
        try {
          await GeolocationService.tracker.start();
          started = true;
        } on PlatformException {
          // permission denied or startup error
        }
        if (!mounted) return;
        if (!started) {
          UtToast.show(
            'No se pudo iniciar el rastreo. Verifica los permisos de ubicación en segundo plano.',
            tone: UtTone.bad,
            duration: const Duration(seconds: 4),
          );
        } else {
          UtToast.show(
            'Rastreo activado. Conectando a ${Preferences.instance.getString(Preferences.url) ?? Preferences.defaultUrl}',
            tone: UtTone.ok,
          );
        }
        setState(() => trackingEnabled = started);
        if (started) {
          _startRealtimeStreamTimer();
        }
      } else {
        developer.log('tracking_toggle_stop');
        await GeolocationService.tracker.stop();
        _stopRealtimeStreamTimer();
        if (mounted) {
          setState(() => trackingEnabled = false);
          UtToast.show('Rastreo en pausa.', duration: const Duration(seconds: 2));
        }
      }
    }
  }

  Future<void> _sendManualPosition() async {
    try {
      await GeolocationService.tracker.requestPosition();
      if (!mounted) return;
      setState(() => lastPositionSent = DateTime.now());
      UtToast.show(
        'Ubicación enviada a ${Preferences.instance.getString(Preferences.url) ?? Preferences.defaultUrl}',
        tone: UtTone.ok,
      );
    } on PlatformException catch (e) {
      if (!mounted) return;
      UtToast.show('Error al enviar ubicación: ${e.message ?? e.code}', tone: UtTone.bad);
    }
  }

  Future<void> _sendSosAlarm() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) {
        final c = UtColors.of(ctx);
        return AlertDialog(
          icon: Container(
            width: 52,
            height: 52,
            decoration: BoxDecoration(color: c.badWeak, shape: BoxShape.circle),
            child: Icon(Icons.warning_amber_rounded, color: c.badInk, size: 28),
          ),
          title: const Text('Alarma SOS'),
          content: const Text(
            'Se enviará una alarma de emergencia con tu ubicación actual al servidor de monitoreo.',
          ),
          actionsAlignment: MainAxisAlignment.end,
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: c.badSolid,
                foregroundColor: Colors.white,
              ),
              onPressed: () => Navigator.pop(ctx, true),
              child: const Text('Enviar alerta'),
            ),
          ],
        );
      },
    );

    if (confirmed == true && mounted) {
      try {
        await GeolocationService.tracker.requestPosition(alarm: 'sos');
        if (!mounted) return;
        HapticFeedback.mediumImpact();
        UtToast.show(
          'Alarma SOS enviada al servidor de monitoreo.',
          tone: UtTone.bad,
          duration: const Duration(seconds: 5),
        );
      } on PlatformException catch (e) {
        if (!mounted) return;
        UtToast.show('Error al enviar SOS: ${e.message ?? e.code}', tone: UtTone.bad);
      }
    }
  }

  Future<void> _copyDeviceId() async {
    final id = Preferences.instance.getString(Preferences.id) ?? '';
    await Clipboard.setData(ClipboardData(text: id));
    if (!mounted) return;
    UtToast.show('ID copiado. Regístralo en Traccar u Odoo Flota.');
  }

  Future<void> _resetToDefaultServer() async {
    await Preferences.resetToDefaultServer();
    await GeolocationService.tracker.setConfig(Preferences.buildConfig());
    if (!mounted) return;
    await _checkServerConnection(showFeedback: true);
    setState(() {});
  }

  Future<void> _handleFinishShift() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) {
        final c = UtColors.of(ctx);
        return AlertDialog(
          icon: Container(
            width: 52,
            height: 52,
            decoration: BoxDecoration(color: c.warnWeak, shape: BoxShape.circle),
            child: Icon(Icons.logout_rounded, color: c.warnInk, size: 26),
          ),
          title: const Text('Finalizar turno'),
          content: const Text(
            'Se detendrá la transmisión de GPS de este bus y se cerrará la sesión del chofer.',
          ),
          actionsAlignment: MainAxisAlignment.end,
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: c.badSolid,
                foregroundColor: Colors.white,
              ),
              onPressed: () => Navigator.pop(ctx, true),
              child: const Text('Finalizar y salir'),
            ),
          ],
        );
      },
    );

    if (confirmed == true && mounted) {
      _stopRealtimeStreamTimer();
      try {
        await GeolocationService.tracker.stop();
      } catch (_) {}
      await Preferences.clearDriverSession();

      if (!mounted) return;
      UtToast.show('Turno finalizado. Rastreo detenido.');

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => const DriverLoginScreen()),
      );
    }
  }

  Future<void> _openSettings() async {
    if (await PasswordService.authenticate(context) && mounted) {
      await Navigator.push(context, MaterialPageRoute(builder: (_) => const SettingsScreen()));
      if (mounted) setState(() {});
    }
  }

  void _openLogs() {
    Navigator.push(context, MaterialPageRoute(builder: (_) => const StatusScreen()));
  }

  // ---------------------------------------------------------------- helpers

  String _accuracyLabel(String? key) => switch (key) {
        'highest' => 'máxima',
        'high' => 'alta',
        'low' => 'baja',
        _ => 'media',
      };

  String _trackingParams() {
    final prefs = Preferences.instance;
    final interval = prefs.getInt(Preferences.interval) ?? 300;
    final distance = prefs.getInt(Preferences.distance) ?? 75;
    final parts = <String>[
      'Cada $interval s',
      if (distance > 0) 'cada $distance m',
      'precisión ${_accuracyLabel(prefs.getString(Preferences.accuracy))}',
      if (prefs.getBool(Preferences.buffer) ?? true) 'con búfer',
    ];
    return parts.join(' · ');
  }

  String? _shiftStartLabel() {
    final raw = Preferences.instance.getString(Preferences.shiftStartTime);
    final start = raw == null ? null : DateTime.tryParse(raw);
    if (start == null) return null;
    final hh = start.hour.toString().padLeft(2, '0');
    final mm = start.minute.toString().padLeft(2, '0');
    return 'desde las $hh:$mm';
  }

  // --------------------------------------------------------------- sections

  Widget _buildConnectionPill() {
    if (checkingServer) {
      return const UtStatusPill(label: 'Verificando', loading: true);
    }
    if (serverReachable == true) {
      return UtStatusPill(
        label: serverResponseTime == null ? 'En línea' : 'En línea · $serverResponseTime',
        tone: UtTone.ok,
      );
    }
    if (serverReachable == false) {
      return const UtStatusPill(label: 'Sin conexión', tone: UtTone.bad);
    }
    return const UtStatusPill(label: 'Sin verificar');
  }

  Widget _buildTrackingPanel() {
    final c = UtColors.of(context);
    final theme = Theme.of(context);
    final live = trackingEnabled;

    return AnimatedContainer(
      duration: UtMotion.dur(context, UtMotion.state),
      curve: UtMotion.out,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: live ? c.okWeak : c.surface,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: live ? c.ok.withValues(alpha: 0.5) : c.border,
          width: live ? 1.5 : 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              UtPulseDot(color: live ? c.ok : c.inkMuted, active: live),
              const SizedBox(width: 6),
              Expanded(
                child: AnimatedSwitcher(
                  duration: UtMotion.dur(context, UtMotion.state),
                  layoutBuilder: (current, previous) => Stack(
                    alignment: Alignment.centerLeft,
                    children: [...previous, if (current != null) current],
                  ),
                  child: Text(
                    live ? 'Transmitiendo' : 'En pausa',
                    key: ValueKey<bool>(live),
                    style: TextStyle(
                      fontSize: 26,
                      height: 1.15,
                      fontWeight: FontWeight.w800,
                      color: live ? c.okInk : c.ink,
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.only(left: 6),
            child: _SinceText(at: lastPositionSent, live: live),
          ),
          const SizedBox(height: 18),
          UtButton(
            label: live ? 'Pausar rastreo' : 'Iniciar rastreo',
            icon: live ? Icons.pause_rounded : Icons.play_arrow_rounded,
            kind: live ? UtButtonKind.outline : UtButtonKind.primary,
            onPressed: () => _toggleTracking(!live),
          ),
          const SizedBox(height: 14),
          Text(
            _trackingParams(),
            style: UtText.figures(c.inkMuted, size: 13, weight: FontWeight.w500),
          ),
          if (Platform.isAndroid) ...[
            const SizedBox(height: 8),
            Text(
              AppLocalizations.of(context)!.disclosureMessage,
              style: theme.textTheme.bodySmall?.copyWith(
                fontSize: 11,
                color: c.inkMuted,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildShiftCard() {
    final c = UtColors.of(context);
    final prefs = Preferences.instance;
    final driverName = prefs.getString(Preferences.driverName) ?? 'Sin conductor';
    final driverCode = prefs.getString(Preferences.driverCode) ?? '';
    final busPlate = prefs.getString(Preferences.busPlate) ?? 'Sin bus';
    final busModel = prefs.getString(Preferences.busModel) ?? '';
    final routeCode = prefs.getString(Preferences.routeCode) ?? '';
    final routeName = prefs.getString(Preferences.routeName) ?? 'Sin ruta asignada';
    final since = _shiftStartLabel();

    return UtCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(color: c.brandWeak, shape: BoxShape.circle),
                child: Icon(Icons.person_rounded, color: c.brand, size: 22),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      driverName,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(color: c.ink, fontSize: 16, fontWeight: FontWeight.w700),
                    ),
                    Text(
                      [
                        if (driverCode.isNotEmpty) driverCode,
                        if (since != null) 'turno $since',
                      ].join(' · '),
                      style: UtText.figures(c.inkMuted, size: 13, weight: FontWeight.w500),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Divider(height: 1, color: c.border),
          const SizedBox(height: 16),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: UtField(
                  label: 'Bus',
                  value: busPlate,
                  caption: busModel,
                  mono: true,
                  big: true,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: UtField(
                  label: 'Ruta',
                  value: routeCode,
                  caption: routeName,
                  big: true,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildQuickActions() {
    final c = UtColors.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: _ActionTile(
            icon: Icons.near_me_rounded,
            title: 'Enviar ubicación',
            subtitle: 'Un envío ahora',
            iconColor: c.brand,
            iconBg: c.brandWeak,
            onTap: _sendManualPosition,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: _ActionTile(
            icon: Icons.warning_amber_rounded,
            title: 'Alarma SOS',
            subtitle: 'Emergencia',
            iconColor: c.badInk,
            iconBg: c.badWeak,
            borderColor: c.badInk.withValues(alpha: 0.3),
            onTap: _sendSosAlarm,
          ),
        ),
      ],
    );
  }

  Widget _buildConnectionCard() {
    final c = UtColors.of(context);
    final currentUrl = Preferences.instance.getString(Preferences.url) ?? Preferences.defaultUrl;
    final isCustomUrl = currentUrl != Preferences.defaultUrl;
    final id = Preferences.instance.getString(Preferences.id) ?? '';

    return UtCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.dns_rounded, color: c.brand, size: 20),
              const SizedBox(width: 8),
              Text(
                'Servidor Traccar',
                style: TextStyle(color: c.ink, fontSize: 16, fontWeight: FontWeight.w700),
              ),
            ],
          ),
          const SizedBox(height: 14),
          UtField(label: 'URL de envío', value: currentUrl, mono: true),
          const SizedBox(height: 14),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(child: UtField(label: 'ID del dispositivo', value: id, mono: true, big: true)),
              IconButton.filledTonal(
                tooltip: 'Copiar ID',
                style: IconButton.styleFrom(minimumSize: const Size(48, 48)),
                onPressed: _copyDeviceId,
                icon: const Icon(Icons.copy_rounded, size: 20),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Regístralo en Traccar (${Preferences.defaultServerIp}:8082) o en Odoo Flota para vincular el vehículo.',
            style: TextStyle(color: c.inkMuted, fontSize: 12, height: 1.35),
          ),
          const SizedBox(height: 16),
          UtButton(
            label: 'Probar conexión',
            icon: Icons.network_check_rounded,
            kind: UtButtonKind.outline,
            loading: checkingServer,
            onPressed: () => _checkServerConnection(showFeedback: true),
          ),
          if (isCustomUrl) ...[
            const SizedBox(height: 8),
            UtButton(
              label: 'Usar servidor por defecto',
              icon: Icons.replay_rounded,
              kind: UtButtonKind.tonal,
              onPressed: _resetToDefaultServer,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildMoreGroup() {
    return UtGroup(
      title: 'Más',
      children: [
        _NavRow(
          icon: Icons.receipt_long_rounded,
          title: 'Registros',
          subtitle: 'Historial de envíos y errores',
          onTap: _openLogs,
        ),
        _NavRow(
          icon: Icons.tune_rounded,
          title: 'Ajustes',
          subtitle: 'Servidor, precisión y avanzados',
          onTap: _openSettings,
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final sections = <Widget>[
      _buildTrackingPanel(),
      _buildShiftCard(),
      _buildQuickActions(),
      _buildConnectionCard(),
      _buildMoreGroup(),
      UtButton(
        label: 'Finalizar turno',
        icon: Icons.logout_rounded,
        kind: UtButtonKind.dangerOutline,
        onPressed: _handleFinishShift,
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('Mi turno'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16),
            child: Center(child: _buildConnectionPill()),
          ),
        ],
      ),
      body: SafeArea(
        top: false,
        child: RefreshIndicator(
          onRefresh: () async {
            _refreshState();
            await _checkServerConnection(showFeedback: true);
          },
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
            children: [
              Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 560),
                  child: Column(
                    children: [
                      for (var i = 0; i < sections.length; i++) ...[
                        if (i > 0) const SizedBox(height: 16),
                        UtEnter(index: i, child: sections[i]),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// "Última posición enviada: hace 12 s", refreshed every second while live.
class _SinceText extends StatefulWidget {
  const _SinceText({required this.at, required this.live});

  final DateTime? at;
  final bool live;

  @override
  State<_SinceText> createState() => _SinceTextState();
}

class _SinceTextState extends State<_SinceText> {
  Timer? _ticker;

  @override
  void initState() {
    super.initState();
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted && widget.live && widget.at != null) setState(() {});
    });
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  String _label() {
    final at = widget.at;
    if (at == null) {
      return widget.live ? 'Esperando la primera posición…' : 'Sin envíos en este turno';
    }
    final s = DateTime.now().difference(at).inSeconds;
    if (s < 5) return 'Última posición enviada: ahora';
    if (s < 60) return 'Última posición enviada: hace $s s';
    final m = s ~/ 60;
    if (m < 60) return 'Última posición enviada: hace $m min';
    return 'Última posición enviada: hace ${m ~/ 60} h';
  }

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return Text(
      _label(),
      style: UtText.figures(c.inkMuted, size: 14, weight: FontWeight.w500),
    );
  }
}

class _ActionTile extends StatelessWidget {
  const _ActionTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.iconColor,
    required this.iconBg,
    required this.onTap,
    this.borderColor,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final Color iconColor;
  final Color iconBg;
  final Color? borderColor;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return UtPressable(
      onTap: onTap,
      radius: 16,
      color: c.surface,
      borderColor: borderColor ?? c.border,
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(color: iconBg, borderRadius: BorderRadius.circular(12)),
            child: Icon(icon, color: iconColor, size: 22),
          ),
          const SizedBox(height: 14),
          Text(
            title,
            style: TextStyle(color: c.ink, fontSize: 15, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 2),
          Text(subtitle, style: TextStyle(color: c.inkMuted, fontSize: 12)),
        ],
      ),
    );
  }
}

class _NavRow extends StatelessWidget {
  const _NavRow({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        child: Row(
          children: [
            Container(
              width: 36,
              height: 36,
              decoration: BoxDecoration(color: c.surfaceAlt, shape: BoxShape.circle),
              child: Icon(icon, color: c.inkMuted, size: 20),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(color: c.ink, fontSize: 15, fontWeight: FontWeight.w600),
                  ),
                  Text(subtitle, style: TextStyle(color: c.inkMuted, fontSize: 12)),
                ],
              ),
            ),
            Icon(Icons.chevron_right_rounded, color: c.inkMuted),
          ],
        ),
      ),
    );
  }
}
