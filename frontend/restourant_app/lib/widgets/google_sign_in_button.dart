import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../core/services/google_sign_in_service.dart';
import '../core/theme/app_colors.dart';
import 'google_web_button_stub.dart'
    if (dart.library.js_interop) 'google_web_button_web.dart';

/// "Continue with Google" button for both Android and web.
///
/// When Google sign-in succeeds it calls [onIdToken] with the Google ID
/// token; the screen then exchanges it for a TastyBite session.
class GoogleSignInButton extends StatefulWidget {
  const GoogleSignInButton({
    super.key,
    required this.onIdToken,
    required this.onError,
    this.enabled = true,
  });

  final Future<void> Function(String idToken) onIdToken;
  final void Function(String message) onError;
  final bool enabled;

  @override
  State<GoogleSignInButton> createState() => _GoogleSignInButtonState();
}

class _GoogleSignInButtonState extends State<GoogleSignInButton> {
  final GoogleSignInService _google = GoogleSignInService.instance;

  late final Future<void> _ready;
  StreamSubscription<String>? _webSubscription;
  bool _busy = false;

  @override
  void initState() {
    super.initState();

    _ready = _google.ensureInitialized();

    if (kIsWeb) {
      // On web, Google's own button starts sign-in; the result comes here.
      _webSubscription = _google.idTokens.listen(
        (idToken) {
          // Sign-in and Create Account can both be on the navigation stack;
          // only the visible screen should react.
          if (!mounted || !(ModalRoute.of(context)?.isCurrent ?? true)) {
            return;
          }
          _handleIdToken(idToken);
        },
        onError: (Object e) {
          if (!mounted || !(ModalRoute.of(context)?.isCurrent ?? true)) {
            return;
          }
          if (e is GoogleSignInException &&
              e.code == GoogleSignInExceptionCode.canceled) {
            return;
          }
          debugPrint('Google sign-in (web) failed: $e');
          widget.onError('Google sign-in failed. Please try again.');
        },
      );
    }
  }

  @override
  void dispose() {
    _webSubscription?.cancel();
    super.dispose();
  }

  Future<void> _handleIdToken(String idToken) async {
    if (_busy) return;
    setState(() => _busy = true);

    try {
      await widget.onIdToken(idToken);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _signInOnMobile() async {
    setState(() => _busy = true);

    try {
      final idToken = await _google.signIn();

      if (idToken == null) return; // User closed the account picker.

      if (!mounted) return;
      setState(() => _busy = false);
      await _handleIdToken(idToken);
    } on GoogleSignInNotConfigured catch (e) {
      debugPrint('$e');
      widget.onError('Google sign-in is not set up for this app yet.');
    } catch (e) {
      debugPrint('Google sign-in failed: $e');
      widget.onError('Google sign-in failed. Please try again.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (kIsWeb) {
      return FutureBuilder<void>(
        future: _ready,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return const Text(
              'Google sign-in is not set up for this app yet.',
              textAlign: TextAlign.center,
              style: TextStyle(color: AppColors.textSecondary),
            );
          }

          if (snapshot.connectionState != ConnectionState.done || _busy) {
            return const SizedBox(
              height: 44,
              child: Center(
                child: CircularProgressIndicator(strokeWidth: 2.5),
              ),
            );
          }

          return Center(
            child: IgnorePointer(
              ignoring: !widget.enabled,
              child: buildGoogleWebButton(),
            ),
          );
        },
      );
    }

    return SizedBox(
      width: double.infinity,
      height: 56,
      child: OutlinedButton(
        onPressed: widget.enabled && !_busy ? _signInOnMobile : null,
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.textPrimary,
          backgroundColor: AppColors.white,
          side: BorderSide(color: Colors.grey.shade300),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
        ),
        child: _busy
            ? const SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(strokeWidth: 2.5),
              )
            : const Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    'G',
                    style: TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF4285F4),
                    ),
                  ),
                  SizedBox(width: 12),
                  Text(
                    'Continue with Google',
                    style: TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
      ),
    );
  }
}

/// "──── or ────" separator between the email form and Google button.
class OrDivider extends StatelessWidget {
  const OrDivider({super.key});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(child: Divider(color: Colors.grey.shade300)),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 12),
          child: Text(
            'or',
            style: TextStyle(color: AppColors.textSecondary),
          ),
        ),
        Expanded(child: Divider(color: Colors.grey.shade300)),
      ],
    );
  }
}
