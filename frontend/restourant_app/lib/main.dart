import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'core/services/api_client.dart';
import 'core/theme/app_theme.dart';
import 'providers/auth_provider.dart';
import 'providers/food_provider.dart';
import 'providers/cart_provider.dart';
import 'providers/favorites_provider.dart';
import 'screens/Splash/splash_screen.dart';
import 'screens/features/welcome_screen.dart';

/// Lets code outside the widget tree (the session-expired handler) navigate
/// and show messages.
final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();
final GlobalKey<ScaffoldMessengerState> scaffoldMessengerKey =
    GlobalKey<ScaffoldMessengerState>();

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize cart before starting the app
  final cartProvider = CartProvider();
  await cartProvider.loadCart();

  final authProvider = AuthProvider();
  final favoritesProvider = FavoritesProvider();

  ApiClient.onSessionExpired = () =>
      _handleSessionExpired(authProvider, favoritesProvider);

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider.value(
          value: authProvider,
        ),
        ChangeNotifierProvider(
          create: (_) => FoodProvider(),
        ),
        ChangeNotifierProvider.value(
          value: cartProvider,
        ),
        ChangeNotifierProvider.value(
          value: favoritesProvider,
        ),
      ],
      child: const RestourantApp(),
    ),
  );
}

bool _handlingSessionExpiry = false;

/// The server rejected the saved token (it expired, or an admin disabled the
/// account). Sign out locally and send the user back to the welcome screen
/// once, even if several requests fail at the same time.
Future<void> _handleSessionExpired(
  AuthProvider authProvider,
  FavoritesProvider favoritesProvider,
) async {
  // Guests have no session to expire.
  if (_handlingSessionExpiry || authProvider.currentUser == null) return;
  _handlingSessionExpiry = true;

  try {
    await authProvider.signOut();
    favoritesProvider.clear();

    navigatorKey.currentState?.pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const WelcomeScreen()),
      (route) => false,
    );

    scaffoldMessengerKey.currentState?.showSnackBar(
      const SnackBar(
        content: Text('Your session has expired. Please sign in again.'),
      ),
    );
  } finally {
    _handlingSessionExpiry = false;
  }
}

class RestourantApp extends StatelessWidget {
  const RestourantApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'TastyBite',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      navigatorKey: navigatorKey,
      scaffoldMessengerKey: scaffoldMessengerKey,
      home: const SplashScreen(),
    );
  }
}
