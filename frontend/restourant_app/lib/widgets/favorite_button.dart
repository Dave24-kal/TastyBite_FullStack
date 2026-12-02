import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/favorites_provider.dart';
import 'sign_in_prompt.dart';

/// Heart icon that adds/removes a food from the user's favourites.
class FavoriteButton extends StatelessWidget {
  const FavoriteButton({
    super.key,
    required this.food,
    this.size = 22,
    this.withBackground = false,
  });

  final Map<String, dynamic> food;
  final double size;

  /// White circle behind the icon, for use on top of food images.
  final bool withBackground;

  @override
  Widget build(BuildContext context) {
    final isFavorite = context.select<FavoritesProvider, bool>(
      (favorites) => favorites.isFavorite(food['id']),
    );

    final icon = Icon(
      isFavorite ? Icons.favorite_rounded : Icons.favorite_border_rounded,
      color: isFavorite ? Colors.redAccent : Colors.grey.shade600,
      size: size,
    );

    return Semantics(
      button: true,
      label: isFavorite ? 'Remove from favourites' : 'Add to favourites',
      child: InkWell(
        customBorder: const CircleBorder(),
        onTap: () async {
          if (!await ensureSignedIn(
            context,
            reason: 'Sign in to save meals to your favourites.',
          )) {
            return;
          }
          if (!context.mounted) return;

          final error = await context.read<FavoritesProvider>().toggle(food);
          if (error != null && context.mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text(error)),
            );
          }
        },
        child: Container(
          padding: const EdgeInsets.all(6),
          decoration: withBackground
              ? const BoxDecoration(color: Colors.white, shape: BoxShape.circle)
              : null,
          child: icon,
        ),
      ),
    );
  }
}
