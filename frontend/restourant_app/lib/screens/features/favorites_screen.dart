import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/config/api_config.dart';
import '../../core/theme/app_colors.dart';
import '../../providers/cart_provider.dart';
import '../../providers/favorites_provider.dart';
import '../../widgets/favorite_button.dart';
import '../../widgets/rating_stars.dart';
import 'meal_details_screen.dart';

class FavoritesScreen extends StatefulWidget {
  const FavoritesScreen({super.key});

  @override
  State<FavoritesScreen> createState() => _FavoritesScreenState();
}

class _FavoritesScreenState extends State<FavoritesScreen> {
  @override
  void initState() {
    super.initState();
    // Refresh, so foods that became unavailable are shown as such.
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => context.read<FavoritesProvider>().load(),
    );
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<FavoritesProvider>();
    final favorites = provider.favorites;

    Widget body;
    if (provider.isLoading && favorites.isEmpty) {
      body = const Center(child: CircularProgressIndicator());
    } else if (provider.errorMessage != null && favorites.isEmpty) {
      body = Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(provider.errorMessage!, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            ElevatedButton(
              onPressed: provider.load,
              child: const Text('Try Again'),
            ),
          ],
        ),
      );
    } else if (favorites.isEmpty) {
      body = const Center(
        child: Padding(
          padding: EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.favorite_border_rounded, size: 72, color: Colors.grey),
              SizedBox(height: 12),
              Text(
                'No favourites yet',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),
              SizedBox(height: 6),
              Text(
                'Tap the heart on any meal to save it here.',
                textAlign: TextAlign.center,
                style: TextStyle(color: AppColors.textSecondary),
              ),
            ],
          ),
        ),
      );
    } else {
      body = RefreshIndicator(
        onRefresh: provider.load,
        child: ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: favorites.length,
          separatorBuilder: (_, _) => const SizedBox(height: 12),
          itemBuilder: (context, index) => _FavoriteTile(food: favorites[index]),
        ),
      );
    }

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: const Text('My Favourites'),
        backgroundColor: Colors.white,
        foregroundColor: AppColors.textPrimary,
        elevation: 0,
      ),
      body: body,
    );
  }
}

class _FavoriteTile extends StatelessWidget {
  const _FavoriteTile({required this.food});

  final Map<String, dynamic> food;

  @override
  Widget build(BuildContext context) {
    final isAvailable = food['is_available'] != false;
    final imageUrl = ApiConfig.resolveImageUrl(food['image_url']?.toString());
    final price = double.tryParse(food['price'].toString()) ?? 0;

    return Opacity(
      opacity: isAvailable ? 1 : 0.55,
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: isAvailable
              ? () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => MealDetailsScreen(meal: food),
                    ),
                  )
              : null,
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Row(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: SizedBox(
                    width: 72,
                    height: 72,
                    child: imageUrl.isNotEmpty
                        ? Image.network(
                            imageUrl,
                            fit: BoxFit.cover,
                            errorBuilder: (_, _, _) => const _ImagePlaceholder(),
                          )
                        : const _ImagePlaceholder(),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        food['name']?.toString() ?? 'Meal',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        isAvailable
                            ? 'ETB ${price.toStringAsFixed(2)}'
                            : 'Currently unavailable',
                        style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: isAvailable
                              ? AppColors.primary
                              : AppColors.textSecondary,
                        ),
                      ),
                      const SizedBox(height: 4),
                      RatingBadge(food: food),
                    ],
                  ),
                ),
                Column(
                  children: [
                    FavoriteButton(food: food),
                    if (isAvailable)
                      IconButton(
                        tooltip: 'Add to cart',
                        icon: const Icon(
                          Icons.add_shopping_cart_rounded,
                          color: AppColors.primary,
                        ),
                        onPressed: () {
                          context
                              .read<CartProvider>()
                              .addToCart(meal: food, quantity: 1);
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text('${food['name']} added to cart!'),
                            ),
                          );
                        },
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ImagePlaceholder extends StatelessWidget {
  const _ImagePlaceholder();

  @override
  Widget build(BuildContext context) {
    return Container(
      color: AppColors.primary.withValues(alpha: 0.10),
      child: const Icon(Icons.restaurant_rounded, color: AppColors.primary),
    );
  }
}
