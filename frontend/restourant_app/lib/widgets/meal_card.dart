import 'package:flutter/material.dart';

import '../core/config/api_config.dart';
import '../core/theme/app_colors.dart';
import '../screens/features/meal_details_screen.dart';
import 'favorite_button.dart';
import 'rating_stars.dart';

/// Grid card for one meal: photo, favourite heart, name, price and rating.
/// Tapping it opens the meal's details.
class MealCard extends StatelessWidget {
  const MealCard({super.key, required this.meal});

  final Map<String, dynamic> meal;

  /// Height to give each card in a grid (SliverGridDelegate.mainAxisExtent).
  static const double height = 220;

  @override
  Widget build(BuildContext context) {
    final name = meal['name']?.toString() ?? 'Unnamed food';
    final price = meal['price'];
    final priceText = price == null ? 'Price unavailable' : '$price ETB';
    final imageUrl = meal['image_url']?.toString() ?? '';

    return GestureDetector(
      onTap: () {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => MealDetailsScreen(meal: meal),
          ),
        );
      },
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: Colors.grey.shade200),
        ),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Stack(
                children: [
                  Container(
                    height: 105,
                    width: double.infinity,
                    decoration: BoxDecoration(
                      color: AppColors.primary.withValues(alpha: 0.10),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: imageUrl.isNotEmpty
                          ? Image.network(
                              ApiConfig.resolveImageUrl(imageUrl),
                              width: double.infinity,
                              height: 105,
                              fit: BoxFit.cover,
                              loadingBuilder: (context, child, progress) {
                                if (progress == null) return child;
                                return const Center(
                                  child: CircularProgressIndicator(
                                    color: AppColors.primary,
                                  ),
                                );
                              },
                              errorBuilder: (context, error, stackTrace) =>
                                  const _MealIcon(),
                            )
                          : const _MealIcon(),
                    ),
                  ),
                  if (meal['is_sold_out'] == true)
                    Positioned(
                      left: 6,
                      bottom: 6,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        decoration: BoxDecoration(
                          color: Colors.black.withValues(alpha: 0.75),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Text(
                          'Sold out today',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ),
                  Positioned(
                    top: 4,
                    right: 4,
                    child: FavoriteButton(
                      food: meal,
                      size: 18,
                      withBackground: true,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF1F2937),
                ),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      priceText,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: AppColors.primary,
                      ),
                    ),
                  ),
                  RatingBadge(food: meal, fontSize: 11),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MealIcon extends StatelessWidget {
  const _MealIcon();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Icon(
        Icons.restaurant_rounded,
        size: 48,
        color: AppColors.primary,
      ),
    );
  }
}

/// A 2-column grid of [MealCard]s that scrolls with its parent.
class MealGrid extends StatelessWidget {
  const MealGrid({super.key, required this.meals});

  final List<Map<String, dynamic>> meals;

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: meals.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 14,
        mainAxisSpacing: 14,
        mainAxisExtent: MealCard.height,
      ),
      itemBuilder: (context, index) => MealCard(meal: meals[index]),
    );
  }
}
