import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme/app_colors.dart';
import '../providers/auth_provider.dart';
import '../screens/features/create_account_screen.dart';
import '../screens/features/sign_up_screen.dart';

/// True when someone is signed in. Guests can browse the menu and fill a
/// cart, but need an account for orders, favourites and their profile.
bool isSignedIn(BuildContext context) =>
    context.read<AuthProvider>().currentUser != null;

/// Returns true if the user is signed in. Otherwise explains why an account
/// is needed and offers to sign in or create one, then returns false.
/// (Signing in replaces the screen stack with the home screen; the cart is
/// kept, so the guest can carry on where they left off.)
Future<bool> ensureSignedIn(
  BuildContext context, {
  String reason = 'Please sign in to continue.',
}) async {
  if (isSignedIn(context)) return true;

  final choice = await showModalBottomSheet<String>(
    context: context,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (sheetContext) => SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 24, 24, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Icon(
              Icons.lock_person_outlined,
              size: 48,
              color: AppColors.primary,
            ),
            const SizedBox(height: 12),
            const Text(
              'Sign in required',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(
              reason,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppColors.textSecondary),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: () => Navigator.pop(sheetContext, 'sign-in'),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              child: const Text('Sign In'),
            ),
            const SizedBox(height: 8),
            OutlinedButton(
              onPressed: () => Navigator.pop(sheetContext, 'create'),
              style: OutlinedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 14),
              ),
              child: const Text('Create Account'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(sheetContext),
              child: const Text('Not now'),
            ),
          ],
        ),
      ),
    ),
  );

  if (!context.mounted || choice == null) return false;

  Navigator.push(
    context,
    MaterialPageRoute(
      builder: (_) =>
          choice == 'sign-in' ? const SignUpScreen() : const CreateAccountScreen(),
    ),
  );
  return false;
}
