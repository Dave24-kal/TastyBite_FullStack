import 'package:flutter/foundation.dart';

import '../core/services/account_service.dart';
import '../core/services/api_client.dart';
import '../core/services/authentication_service.dart';

class AuthProvider extends ChangeNotifier {
  final AuthenticationService _authService = AuthenticationService();
  final AccountService _accountService = AccountService();

  bool _isLoading = false;
  String? _errorMessage;
  Map<String, dynamic>? _currentUser;

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;
  Map<String, dynamic>? get currentUser => _currentUser;

  /// False for Google-only accounts that have never set a password.
  bool get hasPassword => _currentUser?['has_password'] as bool? ?? true;

  /// Updates name and/or phone. Returns null on success, else an error
  /// message to show.
  Future<String?> updateProfile({String? fullName, String? phone}) async {
    try {
      _currentUser = await _accountService.updateProfile(
        fullName: fullName,
        phone: phone,
      );
      notifyListeners();
      return null;
    } on ApiException catch (e) {
      return e.message;
    }
  }

  /// Changes (or, for Google-only accounts, sets) the password. Returns null
  /// on success, else an error message to show.
  Future<String?> changePassword({
    String? currentPassword,
    required String newPassword,
  }) async {
    try {
      await _accountService.changePassword(
        currentPassword: currentPassword,
        newPassword: newPassword,
      );

      if (!hasPassword) {
        // Refresh so the profile switches from "Set" to "Change password".
        await loadCurrentUser();
      }

      return null;
    } on ApiException catch (e) {
      return e.message;
    }
  }

  Future<bool> register({
  required String fullName,
  required String phone,
  required String email,
  required String password,
}) async {
  _isLoading = true;
  _errorMessage = null;
  notifyListeners();

  try {
    await _authService.register(
      fullName: fullName,
      phone: phone,
      email: email,
      password: password,
    );

    final signInSuccess = await signIn(
      email: email,
      password: password,
    );

    if (!signInSuccess) {
      return false;
    }

    return true;
  } on AuthException catch (e) {
    _isLoading = false;
    _errorMessage = _getAuthErrorMessage(e);
    notifyListeners();

    return false;
  } catch (e) {
    _isLoading = false;
    _errorMessage = 'Something went wrong. Please try again.';
    notifyListeners();

    return false;
  }
}
  Future<bool> signIn({
    required String email,
    required String password,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      await _authService.signIn(
  email: email,
  password: password,
);

final userLoaded = await loadCurrentUser();

if (!userLoaded) {
  await _authService.signOut();
  _currentUser = null;
  _isLoading = false;
  notifyListeners();
  return false;
}

_isLoading = false;
notifyListeners();

return true;
    } on AuthException catch (e) {
      _isLoading = false;
      _errorMessage = _getAuthErrorMessage(e);
      notifyListeners();
      return false;
    } catch (e) {
      _isLoading = false;
      _errorMessage = 'Something went wrong. Please try again.';
      notifyListeners();
      return false;
    }
  }

  /// Signs in (or creates the account) with a Google ID token.
  Future<bool> signInWithGoogle({
    required String idToken,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      await _authService.signInWithGoogle(idToken: idToken);

      final userLoaded = await loadCurrentUser();

      if (!userLoaded) {
        await _authService.signOut();
        _currentUser = null;
        _isLoading = false;
        notifyListeners();
        return false;
      }

      _isLoading = false;
      notifyListeners();
      return true;
    } on AuthException catch (e) {
      _isLoading = false;
      _errorMessage = _getAuthErrorMessage(e);
      notifyListeners();
      return false;
    } catch (e) {
      _isLoading = false;
      _errorMessage = 'Something went wrong. Please try again.';
      notifyListeners();
      return false;
    }
  }

  Future<bool> loadCurrentUser() async {
  _errorMessage = null;
  notifyListeners();

  try {
    final user = await _authService.getCurrentUser();

    _currentUser = user;

    notifyListeners();

    return true;
  } on AuthException catch (e) {
    _currentUser = null;
    _errorMessage = _getAuthErrorMessage(e);

    notifyListeners();

    return false;
  } catch (e) {
    _currentUser = null;
    _errorMessage = 'Unable to load your account. Please try again.';

    notifyListeners();

    return false;
  }
}
Future<void> signOut() async {
  await _authService.signOut();

  _currentUser = null;
  _errorMessage = null;

  notifyListeners();
}

  String _getAuthErrorMessage(AuthException e) {
  switch (e.code) {
    case 'email-already-in-use':
      return 'An account already exists with this email.';

    case 'phone-already-in-use':
      return 'This phone number is already registered.';

    case 'account-already-exists':
      return 'An account already exists with these details.';

    case 'invalid-email':
      return 'Please enter a valid email address.';

    case 'weak-password':
      return 'Your password is too weak.';

    case 'user-not-found':
      return 'No account found with this email.';

    case 'wrong-password':
      return 'Incorrect email or password.';

    case 'network-request-failed':
      return 'Please check your internet connection.';

    case 'operation-not-allowed':
      return 'Email and password authentication is not enabled.';

    case 'invalid-credentials':
      return 'Incorrect email or password.';

    case 'invalid-data':
      return 'Please check your email and password.';

    case 'server-error':
      return 'The server encountered a problem. Please try again.';

    case 'not-authenticated':
      return 'Please sign in to continue.';

    case 'session-expired':
      return 'Your session has expired. Please sign in again.';

    case 'invalid-server-response':
      return 'The server returned an invalid response.';

    case 'invalid-token':
      return 'This reset link is invalid or has expired. Please request a new one.';

    case 'google-sign-in-failed':
      return 'Google sign-in failed. Please try again.';

    case 'google-account-conflict':
      return 'This email is already linked to a different Google account.';

    case 'google-not-configured':
      return 'Google sign-in is not available right now.';

    default:
      return 'Unable to create your account. Please try again.';
  }
}
}
