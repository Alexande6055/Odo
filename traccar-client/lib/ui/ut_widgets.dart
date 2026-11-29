import 'package:flutter/material.dart';

import 'ut_theme.dart';

/// Pressable surface: scales to 0.97 on press (strong ease-out), keeps the
/// Material ripple, and is the base for every tappable card and button.
class UtPressable extends StatefulWidget {
  const UtPressable({
    super.key,
    required this.onTap,
    required this.child,
    this.radius = 14,
    this.color,
    this.borderColor,
    this.padding = EdgeInsets.zero,
    this.scale = 0.97,
  });

  final VoidCallback? onTap;
  final Widget child;
  final double radius;
  final Color? color;
  final Color? borderColor;
  final EdgeInsetsGeometry padding;
  final double scale;

  @override
  State<UtPressable> createState() => _UtPressableState();
}

class _UtPressableState extends State<UtPressable> {
  bool _down = false;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final enabled = widget.onTap != null;
    return AnimatedScale(
      scale: _down && enabled ? widget.scale : 1,
      duration: UtMotion.dur(context, UtMotion.press),
      curve: UtMotion.out,
      child: Material(
        color: widget.color ?? c.surface,
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(widget.radius),
          side: widget.borderColor == null
              ? BorderSide.none
              : BorderSide(color: widget.borderColor!),
        ),
        child: InkWell(
          onTap: widget.onTap,
          onHighlightChanged: (value) {
            if (_down != value) setState(() => _down = value);
          },
          child: Padding(padding: widget.padding, child: widget.child),
        ),
      ),
    );
  }
}

enum UtButtonKind { primary, tonal, outline, danger, dangerOutline }

/// Large button for the driver (min 52 px high, full width by default).
class UtButton extends StatelessWidget {
  const UtButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.kind = UtButtonKind.primary,
    this.loading = false,
    this.expand = true,
    this.height = 52,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final UtButtonKind kind;
  final bool loading;
  final bool expand;
  final double height;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    Color bg;
    Color fg;
    Color? border;
    switch (kind) {
      case UtButtonKind.primary:
        bg = c.brand;
        fg = c.onBrand;
      case UtButtonKind.tonal:
        bg = c.brandWeak;
        fg = c.brand;
      case UtButtonKind.outline:
        bg = c.surface;
        fg = c.ink;
        border = c.borderStrong;
      case UtButtonKind.danger:
        bg = c.badSolid;
        fg = Colors.white;
      case UtButtonKind.dangerOutline:
        bg = c.surface;
        fg = c.badInk;
        border = c.badInk.withValues(alpha: 0.5);
    }
    final disabled = onPressed == null || loading;

    final content = Row(
      mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (loading)
          SizedBox(
            width: 18,
            height: 18,
            child: CircularProgressIndicator(strokeWidth: 2.2, color: fg),
          )
        else if (icon != null)
          Icon(icon, size: 20, color: fg),
        if (loading || icon != null) const SizedBox(width: 10),
        Flexible(
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(color: fg, fontSize: 16, fontWeight: FontWeight.w700),
          ),
        ),
      ],
    );

    return Opacity(
      opacity: onPressed == null && !loading ? 0.45 : 1,
      child: UtPressable(
        onTap: disabled ? null : onPressed,
        radius: 14,
        color: bg,
        borderColor: border,
        padding: EdgeInsets.symmetric(horizontal: expand ? 16 : 20),
        child: SizedBox(height: height, child: content),
      ),
    );
  }
}

/// Plain bordered card. Not tappable; use [UtPressable] for that.
class UtCard extends StatelessWidget {
  const UtCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.color,
    this.borderColor,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color? color;
  final Color? borderColor;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: color ?? c.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor ?? c.border),
      ),
      child: child,
    );
  }
}

/// Group of rows inside one card, separated by hairlines (settings, links).
class UtGroup extends StatelessWidget {
  const UtGroup({super.key, required this.children, this.title});

  final String? title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final rows = <Widget>[];
    for (var i = 0; i < children.length; i++) {
      if (i > 0) rows.add(Divider(height: 1, color: c.border));
      rows.add(children[i]);
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (title != null) UtSectionLabel(title!),
        Material(
          color: c.surface,
          clipBehavior: Clip.antiAlias,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: c.border),
          ),
          child: Column(children: rows),
        ),
      ],
    );
  }
}

class UtSectionLabel extends StatelessWidget {
  const UtSectionLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    return Padding(
      padding: const EdgeInsets.only(left: 4, bottom: 8),
      child: Text(
        text,
        style: TextStyle(color: c.inkMuted, fontSize: 13, fontWeight: FontWeight.w700),
      ),
    );
  }
}

/// Small status pill with a dot (or spinner) and a short label.
class UtStatusPill extends StatelessWidget {
  const UtStatusPill({
    super.key,
    required this.label,
    this.tone = UtTone.neutral,
    this.loading = false,
    this.mono = false,
  });

  final String label;
  final UtTone tone;
  final bool loading;
  final bool mono;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final ink = c.toneInk(tone);
    return AnimatedContainer(
      duration: UtMotion.dur(context, UtMotion.state),
      curve: UtMotion.out,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: c.toneWeak(tone),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (loading)
            SizedBox(
              width: 10,
              height: 10,
              child: CircularProgressIndicator(strokeWidth: 2, color: ink),
            )
          else
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(color: ink, shape: BoxShape.circle),
            ),
          const SizedBox(width: 7),
          Flexible(
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: (mono ? UtText.mono(ink, size: 12) : UtText.figures(ink, size: 12))
                  .copyWith(fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

/// Live indicator: a dot with a ring that expands and fades. Only runs while
/// [active]; static when motion is reduced.
class UtPulseDot extends StatefulWidget {
  const UtPulseDot({super.key, required this.color, this.active = true, this.size = 12});

  final Color color;
  final bool active;
  final double size;

  @override
  State<UtPulseDot> createState() => _UtPulseDotState();
}

class _UtPulseDotState extends State<UtPulseDot> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1600),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _sync();
  }

  @override
  void didUpdateWidget(covariant UtPulseDot oldWidget) {
    super.didUpdateWidget(oldWidget);
    _sync();
  }

  void _sync() {
    final run = widget.active && !UtMotion.reduced(context);
    if (run && !_controller.isAnimating) {
      _controller.repeat();
    } else if (!run && _controller.isAnimating) {
      _controller.stop();
      _controller.value = 0;
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final size = widget.size;
    return SizedBox(
      width: size * 2.4,
      height: size * 2.4,
      child: AnimatedBuilder(
        animation: _controller,
        builder: (context, _) {
          final t = Curves.easeOut.transform(_controller.value);
          return Stack(
            alignment: Alignment.center,
            children: [
              if (widget.active)
                Opacity(
                  opacity: (1 - t) * 0.45,
                  child: Container(
                    width: size * (1 + 1.4 * t),
                    height: size * (1 + 1.4 * t),
                    decoration: BoxDecoration(color: widget.color, shape: BoxShape.circle),
                  ),
                ),
              Container(
                width: size,
                height: size,
                decoration: BoxDecoration(color: widget.color, shape: BoxShape.circle),
              ),
            ],
          );
        },
      ),
    );
  }
}

/// Fades and lifts its child 10 px once, when first shown. Staggered by
/// [index] (40 ms per step, capped), skipped entirely under reduced motion.
class UtEnter extends StatefulWidget {
  const UtEnter({super.key, required this.child, this.index = 0});

  final Widget child;
  final int index;

  @override
  State<UtEnter> createState() => _UtEnterState();
}

class _UtEnterState extends State<UtEnter> with SingleTickerProviderStateMixin {
  int get _delayMs => 40 * (widget.index > 6 ? 6 : widget.index);

  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: Duration(milliseconds: UtMotion.enter.inMilliseconds + _delayMs),
  );
  late final Animation<double> _curve;

  @override
  void initState() {
    super.initState();
    final delay = _delayMs;
    final total = UtMotion.enter.inMilliseconds + delay;
    _curve = CurvedAnimation(
      parent: _controller,
      curve: Interval(delay / total, 1, curve: UtMotion.out),
    );
  }

  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    if (UtMotion.reduced(context)) {
      _controller.value = 1;
    } else {
      _controller.forward();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _curve,
      child: widget.child,
      builder: (context, child) => Opacity(
        opacity: _curve.value,
        child: Transform.translate(
          offset: Offset(0, 10 * (1 - _curve.value)),
          child: child,
        ),
      ),
    );
  }
}

/// Label above a value: "Placa" / "TBA-1001".
class UtField extends StatelessWidget {
  const UtField({
    super.key,
    required this.label,
    required this.value,
    this.caption,
    this.mono = false,
    this.big = false,
  });

  final String label;
  final String value;
  final String? caption;
  final bool mono;
  final bool big;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final size = big ? 20.0 : 15.0;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: TextStyle(color: c.inkMuted, fontSize: 12, fontWeight: FontWeight.w600)),
        const SizedBox(height: 3),
        Text(
          value,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: mono
              ? UtText.mono(c.ink, size: size, weight: FontWeight.w700)
              : UtText.figures(c.ink, size: size, weight: FontWeight.w700),
        ),
        if (caption != null && caption!.isNotEmpty) ...[
          const SizedBox(height: 2),
          Text(
            caption!,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(color: c.inkMuted, fontSize: 12),
          ),
        ],
      ],
    );
  }
}

/// Origin to destination as a vertical line (same idea as the metro-style
/// stop bar in the Odoo dashboard).
class UtRouteLine extends StatelessWidget {
  const UtRouteLine({super.key, required this.origin, required this.destination});

  final String origin;
  final String destination;

  @override
  Widget build(BuildContext context) {
    final c = UtColors.of(context);
    final style = TextStyle(color: c.ink, fontSize: 14, fontWeight: FontWeight.w600);
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: 18,
            child: Column(
              children: [
                const SizedBox(height: 4),
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(
                    color: c.surface,
                    shape: BoxShape.circle,
                    border: Border.all(color: c.brand, width: 3),
                  ),
                ),
                Expanded(child: Container(width: 3, color: c.brand.withValues(alpha: 0.35))),
                Container(
                  width: 12,
                  height: 12,
                  decoration: BoxDecoration(color: c.brand, shape: BoxShape.circle),
                ),
                const SizedBox(height: 4),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(origin, style: style),
                const SizedBox(height: 14),
                Text(destination, style: style),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
