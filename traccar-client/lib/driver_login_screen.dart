import 'dart:developer' as developer;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:traccar_client/geolocation_service.dart';
import 'package:traccar_client/main.dart';
import 'package:traccar_client/main_screen.dart';
import 'package:traccar_client/models/fleet_models.dart';
import 'package:traccar_client/preferences.dart';

import 'ui/ut_theme.dart';
import 'ui/ut_toast.dart';
import 'ui/ut_widgets.dart';

class DriverLoginScreen extends StatefulWidget {
  const DriverLoginScreen({super.key});

  @override
  State<DriverLoginScreen> createState() => _DriverLoginScreenState();
}

class _DriverLoginScreenState extends State<DriverLoginScreen> {
  final _formKey = GlobalKey<FormState>();

  DriverInfo? _selectedDriver = FleetCatalog.drivers.first;
  BusInfo? _selectedBus = FleetCatalog.buses.first;
  RouteInfo? _selectedRoute = FleetCatalog.routes.first;

  final TextEditingController _pinController = TextEditingController(text: '1234');
  final TextEditingController _customDriverController = TextEditingController();
  final TextEditingController _customPlateController = TextEditingController();
  final TextEditingController _customImeiController = TextEditingController();
  final TextEditingController _customRouteController = TextEditingController();

  bool _isCustomDriver = false;
  bool _isCustomBus = false;
  bool _isCustomRoute = false;
  bool _loading = false;
  bool _showPin = false;
  String? _pinError;

  @override
  void dispose() {
    _pinController.dispose();
    _customDriverController.dispose();
    _customPlateController.dispose();
    _customImeiController.dispose();
    _customRouteController.dispose();
    super.dispose();
  }

  Future<void> _handleStartShift() async {
    if (_loading) return;
    if (!_formKey.currentState!.validate()) return;

    final driverName = _isCustomDriver
        ? _customDriverController.text.trim()
        : _selectedDriver?.name ?? '';
    final driverCode = _isCustomDriver
        ? 'CH-PERS'
        : _selectedDriver?.code ?? '';

    // PIN check for catalog drivers
    if (!_isCustomDriver && _selectedDriver != null) {
      if (_pinController.text.trim() != _selectedDriver!.pin) {
        HapticFeedback.lightImpact();
        setState(() => _pinError = 'PIN incorrecto');
        return;
      }
    }

    final busPlate = _isCustomBus
        ? _customPlateController.text.trim().toUpperCase()
        : _selectedBus?.plate ?? '';
    final busModel = _isCustomBus
        ? 'Bus Personalizado'
        : _selectedBus?.model ?? '';
    final busImei = _isCustomBus
        ? _customImeiController.text.trim()
        : _selectedBus?.imei ?? '';

    final routeCode = _isCustomRoute
        ? 'RUTA-ESP'
        : _selectedRoute?.code ?? '';
    final routeName = _isCustomRoute
        ? _customRouteController.text.trim()
        : _selectedRoute?.name ?? '';

    setState(() => _loading = true);

    try {
      // 0. Ensure real-time continuous streaming parameters (5s interval, 0m distance, wakeLock ON)
      await Preferences.instance.setInt(Preferences.interval, 5);
      await Preferences.instance.setInt(Preferences.distance, 0);
      await Preferences.instance.setString(Preferences.accuracy, 'highest');
      await Preferences.instance.setBool(Preferences.wakelock, true);
      await Preferences.instance.setBool(Preferences.stopDetection, false);

      // 1. Save session and configure specific Bus IMEI
      await Preferences.saveDriverSession(
        driver: driverName,
        code: driverCode,
        plate: busPlate,
        model: busModel,
        imei: busImei,
        rCode: routeCode,
        rName: routeName,
      );

      // 2. Apply new config to Traccar Tracker
      await GeolocationService.tracker.setConfig(Preferences.buildConfig());

      // 3. Start continuous GPS tracking exclusively for this bus and route
      var trackingStarted = false;
      try {
        await GeolocationService.tracker.start();
        trackingStarted = true;
        await GeolocationService.tracker.requestPosition();
      } on PlatformException catch (e) {
        developer.log('Error starting tracking: ${e.message}');
      }

      if (!mounted) return;

      if (trackingStarted) {
        UtToast.show(
          'Turno iniciado: $busPlate en $routeCode. Rastreo activo.',
          tone: UtTone.ok,
          duration: const Duration(seconds: 4),
        );
      } else {
        UtToast.show(
          'Turno registrado. Revisa los permisos de ubicación en tu teléfono.',
          tone: UtTone.warn,
          duration: const Duration(seconds: 5),
        );
      }

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => MainScreen(key: mainScreenKey)),
      );
    } catch (e) {
      if (!mounted) return;
      UtToast.show('Error al iniciar turno: $e', tone: UtTone.bad);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final keyboardOpen = MediaQuery.viewInsetsOf(context).bottom > 0;

    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: SingleChildScrollView(
          keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
          padding: const EdgeInsets.fromLTRB(16, 24, 16, 24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    UtEnter(index: 0, child: _buildHeader(c)),
                    const SizedBox(height: 24),
                    UtEnter(index: 1, child: _buildDriverStep()),
                    const SizedBox(height: 16),
                    UtEnter(index: 2, child: _buildBusStep()),
                    const SizedBox(height: 16),
                    UtEnter(index: 3, child: _buildRouteStep()),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
      bottomNavigationBar: keyboardOpen ? null : _buildBottomBar(c),
    );
  }

  // ----------------------------------------------------------------- header

  Widget _buildHeader(UtColors c) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 52,
          height: 52,
          decoration: BoxDecoration(
            color: c.brand,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Icon(Icons.directions_bus_rounded, size: 28, color: c.onBrand),
        ),
        const SizedBox(height: 20),
        Text(
          'Iniciar turno',
          style: TextStyle(
            color: c.ink,
            fontSize: 30,
            height: 1.1,
            fontWeight: FontWeight.w800,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'Identifícate y elige tu bus y tu ruta. El rastreo empieza al confirmar.',
          style: TextStyle(color: c.inkMuted, fontSize: 15, height: 1.4),
        ),
        const SizedBox(height: 14),
        UtStatusPill(
          label: 'Servidor ${Preferences.defaultServerIp}:${Preferences.defaultServerPort}',
          mono: true,
        ),
      ],
    );
  }

  // ------------------------------------------------------------------ steps

  Widget _buildDriverStep() {
    return _Step(
      number: 1,
      title: 'Chofer',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          DropdownButtonFormField<DriverInfo?>(
            isExpanded: true,
            value: _isCustomDriver ? null : _selectedDriver,
            borderRadius: BorderRadius.circular(12),
            decoration: const InputDecoration(
              labelText: 'Conductor registrado',
              prefixIcon: Icon(Icons.badge_rounded),
            ),
            items: [
              ...FleetCatalog.drivers.map(
                (driver) => DropdownMenuItem(
                  value: driver,
                  child: Text(
                    '${driver.name} (${driver.code})',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ),
              const DropdownMenuItem(
                value: null,
                child: Text('Otro conductor…'),
              ),
            ],
            onChanged: (val) {
              setState(() {
                if (val == null) {
                  _isCustomDriver = true;
                  _selectedDriver = null;
                } else {
                  _isCustomDriver = false;
                  _selectedDriver = val;
                }
              });
            },
          ),
          if (_isCustomDriver) ...[
            const SizedBox(height: 12),
            TextFormField(
              controller: _customDriverController,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(
                labelText: 'Nombre y apellido',
                prefixIcon: Icon(Icons.person_outline_rounded),
              ),
              validator: (val) =>
                  (val == null || val.trim().isEmpty) ? 'Ingresa el nombre del chofer' : null,
            ),
          ],
          const SizedBox(height: 12),
          TextFormField(
            controller: _pinController,
            keyboardType: TextInputType.number,
            textInputAction: TextInputAction.done,
            obscureText: !_showPin,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
            onChanged: (_) {
              if (_pinError != null) setState(() => _pinError = null);
            },
            onFieldSubmitted: (_) => _handleStartShift(),
            decoration: InputDecoration(
              labelText: 'PIN de seguridad',
              prefixIcon: const Icon(Icons.lock_outline_rounded),
              errorText: _pinError,
              suffixIcon: IconButton(
                tooltip: _showPin ? 'Ocultar PIN' : 'Mostrar PIN',
                icon: Icon(
                  _showPin ? Icons.visibility_off_outlined : Icons.visibility_outlined,
                ),
                onPressed: () => setState(() => _showPin = !_showPin),
              ),
            ),
            validator: (val) =>
                (val == null || val.isEmpty) ? 'Ingresa tu PIN de acceso' : null,
          ),
        ],
      ),
    );
  }

  Widget _buildBusStep() {
    final c = UtColors.of(context);
    return _Step(
      number: 2,
      title: 'Bus',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          DropdownButtonFormField<BusInfo?>(
            isExpanded: true,
            value: _isCustomBus ? null : _selectedBus,
            borderRadius: BorderRadius.circular(12),
            decoration: const InputDecoration(
              labelText: 'Bus / vehículo',
              prefixIcon: Icon(Icons.commute_rounded),
            ),
            items: [
              ...FleetCatalog.buses.map(
                (bus) => DropdownMenuItem(
                  value: bus,
                  child: Text(
                    '${bus.plate} · ${bus.model}',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ),
              const DropdownMenuItem(
                value: null,
                child: Text('Otro bus / IMEI…'),
              ),
            ],
            onChanged: (val) {
              setState(() {
                if (val == null) {
                  _isCustomBus = true;
                  _selectedBus = null;
                } else {
                  _isCustomBus = false;
                  _selectedBus = val;
                }
              });
            },
          ),
          if (_isCustomBus) ...[
            const SizedBox(height: 12),
            TextFormField(
              controller: _customPlateController,
              textCapitalization: TextCapitalization.characters,
              decoration: const InputDecoration(
                labelText: 'Placa (ej. TBA-4004)',
                prefixIcon: Icon(Icons.credit_card_rounded),
              ),
              validator: (val) =>
                  (val == null || val.trim().isEmpty) ? 'Ingresa la placa del bus' : null,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _customImeiController,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(
                labelText: 'IMEI / ID de Traccar',
                prefixIcon: Icon(Icons.fingerprint_rounded),
              ),
              validator: (val) =>
                  (val == null || val.trim().isEmpty) ? 'Ingresa el IMEI de Traccar' : null,
            ),
          ] else if (_selectedBus != null) ...[
            const SizedBox(height: 12),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: c.surfaceAlt,
                borderRadius: BorderRadius.circular(12),
              ),
              child: UtField(
                label: 'ID en Traccar',
                value: _selectedBus!.imei,
                mono: true,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildRouteStep() {
    final c = UtColors.of(context);
    return _Step(
      number: 3,
      title: 'Ruta',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          DropdownButtonFormField<RouteInfo?>(
            isExpanded: true,
            value: _isCustomRoute ? null : _selectedRoute,
            borderRadius: BorderRadius.circular(12),
            decoration: const InputDecoration(
              labelText: 'Ruta universitaria',
              prefixIcon: Icon(Icons.map_rounded),
            ),
            items: [
              ...FleetCatalog.routes.map(
                (route) => DropdownMenuItem(
                  value: route,
                  child: Text(
                    '${route.code} · ${route.name}',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ),
              const DropdownMenuItem(
                value: null,
                child: Text('Otra ruta / servicio especial…'),
              ),
            ],
            onChanged: (val) {
              setState(() {
                if (val == null) {
                  _isCustomRoute = true;
                  _selectedRoute = null;
                } else {
                  _isCustomRoute = false;
                  _selectedRoute = val;
                }
              });
            },
          ),
          if (_isCustomRoute) ...[
            const SizedBox(height: 12),
            TextFormField(
              controller: _customRouteController,
              decoration: const InputDecoration(
                labelText: 'Nombre o código de la ruta',
                prefixIcon: Icon(Icons.edit_road_rounded),
              ),
              validator: (val) =>
                  (val == null || val.trim().isEmpty) ? 'Ingresa la ruta' : null,
            ),
          ] else if (_selectedRoute != null) ...[
            const SizedBox(height: 16),
            UtRouteLine(
              origin: _selectedRoute!.origin,
              destination: _selectedRoute!.destination,
            ),
            const SizedBox(height: 12),
            Text(
              '${_selectedRoute!.distanceKm} km · ${_selectedRoute!.durationMin} min estimados',
              style: UtText.figures(c.inkMuted, size: 13, weight: FontWeight.w600),
            ),
          ],
        ],
      ),
    );
  }

  // ------------------------------------------------------------- bottom bar

  Widget _buildBottomBar(UtColors c) {
    final ready = !_isCustomBus && !_isCustomRoute && _selectedBus != null && _selectedRoute != null;
    return Container(
      decoration: BoxDecoration(
        color: c.surface,
        border: Border(top: BorderSide(color: c.border)),
      ),
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
      child: SafeArea(
        top: false,
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (ready) ...[
                  Text(
                    '${_selectedBus!.plate} · ${_selectedRoute!.code}',
                    textAlign: TextAlign.center,
                    style: UtText.mono(c.inkMuted, size: 13),
                  ),
                  const SizedBox(height: 8),
                ],
                UtButton(
                  label: _loading ? 'Iniciando turno…' : 'Iniciar turno',
                  icon: Icons.play_arrow_rounded,
                  loading: _loading,
                  onPressed: _handleStartShift,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  const _Step({required this.number, required this.title, required this.child});

  final int number;
  final String title;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return UtCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 26,
                height: 26,
                alignment: Alignment.center,
                decoration: BoxDecoration(color: c.brandWeak, shape: BoxShape.circle),
                child: Text(
                  '$number',
                  style: UtText.figures(c.brand, size: 13, weight: FontWeight.w800),
                ),
              ),
              const SizedBox(width: 10),
              Text(
                title,
                style: TextStyle(color: c.ink, fontSize: 16, fontWeight: FontWeight.w700),
              ),
            ],
          ),
          const SizedBox(height: 14),
          child,
        ],
      ),
    );
  }
}
