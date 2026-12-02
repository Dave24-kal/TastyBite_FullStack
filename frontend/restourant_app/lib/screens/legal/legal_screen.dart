import 'package:flutter/material.dart';

import '../../core/theme/app_colors.dart';

// NOTE: This is a general starting text, not legal advice. Have it reviewed
// (and fill in the business details) before publishing the app.

class _Section {
  const _Section(this.title, this.body);

  final String title;
  final String body;
}

/// A simple scrolling page of titled sections, used for the Terms &
/// Conditions and the Privacy Policy.
class LegalScreen extends StatelessWidget {
  const LegalScreen._(this.title, this._sections);

  factory LegalScreen.terms() => const LegalScreen._('Terms & Conditions', _terms);

  factory LegalScreen.privacy() => const LegalScreen._('Privacy Policy', _privacy);

  final String title;
  final List<_Section> _sections;

  static const String lastUpdated = 'December 2026';

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        backgroundColor: Colors.white,
        foregroundColor: AppColors.textPrimary,
        elevation: 0,
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const Text(
              'Last updated: $lastUpdated',
              style: TextStyle(color: AppColors.textSecondary),
            ),
            for (final section in _sections) ...[
              const SizedBox(height: 20),
              Text(
                section.title,
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              Text(section.body, style: const TextStyle(height: 1.5)),
            ],
          ],
        ),
      ),
    );
  }
}

const List<_Section> _terms = [
  _Section(
    '1. About TastyBite',
    'TastyBite lets you browse our menu, order meals for delivery and pay '
        'when your order arrives. By creating an account or placing an order '
        'you agree to these terms.',
  ),
  _Section(
    '2. Your account',
    'You must give accurate details, including a phone number we can reach '
        'you on, and keep your password safe. You are responsible for orders '
        'placed from your account. We may disable accounts that are misused.',
  ),
  _Section(
    '3. Orders and prices',
    'Prices are shown in Ethiopian Birr (ETB) and are confirmed when you '
        'place your order. An order is accepted once the restaurant confirms '
        'it. Meals may become unavailable, in which case we will not charge '
        'you for them.',
  ),
  _Section(
    '4. Payment',
    'Orders are currently paid in cash on delivery. Please have the order '
        'total ready when the rider arrives.',
  ),
  _Section(
    '5. Cancelling an order',
    'You can cancel an order in the app while it is still pending. Once the '
        'restaurant has confirmed it, please contact us to ask about '
        'cancelling.',
  ),
  _Section(
    '6. Reviews',
    'You can rate meals you have received. Reviews must be honest and must '
        'not contain offensive or unlawful content. We may remove reviews that '
        'break these rules.',
  ),
  _Section(
    '7. Changes',
    'We may update these terms. If we make important changes we will let '
        'you know in the app. Continuing to use TastyBite means you accept '
        'the updated terms.',
  ),
];

const List<_Section> _privacy = [
  _Section(
    'What we collect',
    'Your name, email address and phone number; the delivery addresses you '
        'save; your orders, favourite meals and reviews. If you sign in with '
        'Google we receive your name, email address and Google account ID.',
  ),
  _Section(
    'How we use it',
    'To deliver your orders and contact you about them, to keep your account '
        'secure (for example password-reset emails), and to improve our menu '
        'and service.',
  ),
  _Section(
    'What others see',
    'Reviews are public and show only your first name and the first letter '
        'of your last name. We do not sell your personal information.',
  ),
  _Section(
    'How we protect it',
    'Passwords are stored only as secure hashes, and the app keeps your '
        'sign-in token in your device\'s secure storage.',
  ),
  _Section(
    'Your choices',
    'You can update your name and phone number, and remove saved addresses, '
        'favourites and reviews, in the app at any time. To have your account '
        'deleted, please contact us.',
  ),
];
