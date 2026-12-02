import 'package:flutter/material.dart';

/// Helpers for filtering and sorting the menu, shared by Home and Explore.
class Menu {
  Menu._();

  static const String allCategories = 'All';

  /// The categories that actually have meals, in alphabetical order.
  /// Categories differing only in case ("pizza" / "Pizza") are merged.
  static List<String> categoriesOf(List<Map<String, dynamic>> foods) {
    final byKey = <String, String>{};

    for (final food in foods) {
      final category = food['category']?.toString().trim() ?? '';
      if (category.isEmpty) continue;
      byKey.putIfAbsent(category.toLowerCase(), () => category);
    }

    final categories = byKey.values.toList()
      ..sort((a, b) => a.toLowerCase().compareTo(b.toLowerCase()));
    return categories;
  }

  /// Meals in [category] ("All" for every meal) whose name, description or
  /// category contains [query].
  static List<Map<String, dynamic>> filter(
    List<Map<String, dynamic>> foods, {
    String category = allCategories,
    String query = '',
  }) {
    final q = query.trim().toLowerCase();
    final c = category.toLowerCase();

    return foods.where((food) {
      final foodCategory = food['category']?.toString().trim().toLowerCase() ?? '';
      if (category != allCategories && foodCategory != c) return false;
      if (q.isEmpty) return true;

      final name = food['name']?.toString().toLowerCase() ?? '';
      final description = food['description']?.toString().toLowerCase() ?? '';
      return name.contains(q) || description.contains(q) || foodCategory.contains(q);
    }).toList();
  }

  static double _rating(Map<String, dynamic> food) =>
      (food['average_rating'] as num?)?.toDouble() ?? 0;

  static int _reviewCount(Map<String, dynamic> food) =>
      (food['review_count'] as num?)?.toInt() ?? 0;

  static double _price(Map<String, dynamic> food) =>
      double.tryParse(food['price']?.toString() ?? '') ?? 0;

  /// Best rated first; among equal ratings, the most reviewed.
  static int byPopularity(Map<String, dynamic> a, Map<String, dynamic> b) {
    final byRating = _rating(b).compareTo(_rating(a));
    return byRating != 0 ? byRating : _reviewCount(b).compareTo(_reviewCount(a));
  }

  static int byPriceLowToHigh(Map<String, dynamic> a, Map<String, dynamic> b) =>
      _price(a).compareTo(_price(b));

  static int byName(Map<String, dynamic> a, Map<String, dynamic> b) =>
      (a['name']?.toString().toLowerCase() ?? '')
          .compareTo(b['name']?.toString().toLowerCase() ?? '');

  /// An icon for a category name, with a generic fallback for new ones.
  static IconData iconFor(String category) {
    final c = category.toLowerCase();

    if (c == allCategories.toLowerCase()) return Icons.restaurant_menu_rounded;
    if (c.contains('burger')) return Icons.lunch_dining_rounded;
    if (c.contains('pizza')) return Icons.local_pizza_rounded;
    if (c.contains('chicken')) return Icons.set_meal_rounded;
    if (c.contains('ethiopian') || c.contains('rice')) return Icons.rice_bowl_rounded;
    if (c.contains('drink') || c.contains('juice') || c.contains('coffee')) {
      return Icons.local_cafe_rounded;
    }
    if (c.contains('dessert') || c.contains('cake') || c.contains('sweet')) {
      return Icons.cake_rounded;
    }
    if (c.contains('salad') || c.contains('vegan') || c.contains('veg')) {
      return Icons.eco_rounded;
    }
    if (c.contains('pasta') || c.contains('noodle')) return Icons.ramen_dining_rounded;
    if (c.contains('breakfast')) return Icons.free_breakfast_rounded;
    if (c.contains('fish') || c.contains('sea')) return Icons.phishing_rounded;
    return Icons.fastfood_rounded;
  }
}
