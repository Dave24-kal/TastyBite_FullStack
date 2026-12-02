import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';

/// The *Web* OAuth client ID from Google Cloud Console.
///
/// Not a secret (it's visible to anyone using the app), so it has a default.
/// Override it at build time if needed:
///   flutter run --dart-define=GOOGLE_WEB_CLIENT_ID=xxxx.apps.googleusercontent.com
///
/// On web it is the app's client ID. On Android it is sent as the
/// serverClientId, so the ID token is issued for (and checked by) our backend.
const String googleWebClientId = String.fromEnvironment(
  'GOOGLE_WEB_CLIENT_ID',
  defaultValue:
      '444245737600-4ct4oikhb8t53662721odudr6mocve7q.apps.googleusercontent.com',
);

class GoogleSignInNotConfigured implements Exception {
  @override
  String toString() =>
      'GOOGLE_WEB_CLIENT_ID is not set. Run the app with '
      '--dart-define=GOOGLE_WEB_CLIENT_ID=<your web client id>.';
}

/// Thin wrapper around the google_sign_in 7.x API.
///
/// Android: call [signIn], which shows Google's account picker.
/// Web: Google's own button (see GoogleSignInButton) starts sign-in, and the
///      result arrives on [idTokens].
class GoogleSignInService {
  GoogleSignInService._();

  static final GoogleSignInService instance = GoogleSignInService._();

  final GoogleSignIn _googleSignIn = GoogleSignIn.instance;
  Future<void>? _initialization;

  bool get isConfigured => googleWebClientId.isNotEmpty;

  /// Initializes the plugin exactly once (calling it twice throws on web).
  Future<void> ensureInitialized() {
    if (!isConfigured) {
      return Future.error(GoogleSignInNotConfigured());
    }

    return _initialization ??= _googleSignIn.initialize(
      clientId: kIsWeb ? googleWebClientId : null,
      serverClientId: kIsWeb ? null : googleWebClientId,
    );
  }

  /// ID tokens from successful sign-ins (used on web, where Google's
  /// rendered button starts the sign-in).
  Stream<String> get idTokens => _googleSignIn.authenticationEvents
      .where((event) => event is GoogleSignInAuthenticationEventSignIn)
      .map(
        (event) =>
            (event as GoogleSignInAuthenticationEventSignIn)
                .user
                .authentication
                .idToken,
      )
      .where((token) => token != null && token.isNotEmpty)
      .cast<String>();

  /// Interactive sign-in for Android/iOS. Returns the Google ID token, or
  /// null if the user closed the account picker.
  Future<String?> signIn() async {
    await ensureInitialized();

    try {
      final account = await _googleSignIn.authenticate();
      final idToken = account.authentication.idToken;

      if (idToken == null || idToken.isEmpty) {
        throw const GoogleSignInException(
          code: GoogleSignInExceptionCode.unknownError,
          description: 'Google did not return an ID token.',
        );
      }

      return idToken;
    } on GoogleSignInException catch (e) {
      if (e.code == GoogleSignInExceptionCode.canceled ||
          e.code == GoogleSignInExceptionCode.interrupted) {
        return null;
      }
      rethrow;
    }
  }

  /// Signs out of Google too, so the next sign-in shows the account picker
  /// instead of silently reusing the last account.
  Future<void> signOut() async {
    if (_initialization == null) return;

    try {
      await _googleSignIn.signOut();
    } catch (e) {
      debugPrint('Google sign-out failed: $e');
    }
  }
}
