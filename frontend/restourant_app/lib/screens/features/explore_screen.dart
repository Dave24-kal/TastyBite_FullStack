import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../core/utils/menu.dart';
import '../../providers/food_provider.dart';
import '../../widgets/meal_card.dart';

enum _MealSort { popular, priceLowToHigh, priceHighToLow, name }

/// The full menu: every available meal, with search, category filter and
/// sorting. Opened from the Explore tab, "See all" and the promo banner.
class ExploreScreen extends StatefulWidget {
  const ExploreScreen({super.key, this.initialCategory = Menu.allCategories});

  final String initialCategory;

  @override
  State<ExploreScreen> createState() => _ExploreScreenState();
}

class _ExploreScreenState extends State<ExploreScreen> {
  final TextEditingController _searchController = TextEditingController();
  late String _category = widget.initialCategory;
  String _query = '';
  _MealSort _sort = _MealSort.popular;

  static const Map<_MealSort, String> _sortLabels = {
    _MealSort.popular: 'Most popular',
    _MealSort.priceLowToHigh: 'Price: low to high',
    _MealSort.priceHighToLow: 'Price: high to low',
    _MealSort.name: 'Name (A–Z)',
  };

  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final foods = context.read<FoodProvider>();
      if (foods.foods.isEmpty && !foods.isLoading) foods.fetchFoods();
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<Map<String, dynamic>> _visibleMeals(List<Map<String, dynamic>> foods) {
    final meals = Menu.filter(foods, category: _category, query: _query);

    switch (_sort) {
      case _MealSort.popular:
        meals.sort(Menu.byPopularity);
      case _MealSort.priceLowToHigh:
        meals.sort(Menu.byPriceLowToHigh);
      case _MealSort.priceHighToLow:
        meals.sort((a, b) => Menu.byPriceLowToHigh(b, a));
      case _MealSort.name:
        meals.sort(Menu.byName);
    }

    return meals;
  }

  void _clearFilters() {
    _searchController.clear();
    setState(() {
      _query = '';
      _category = Menu.allCategories;
    });
  }

  @override
  Widget build(BuildContext context) {
    final foodProvider = context.watch<FoodProvider>();
    final categories = [Menu.allCategories, ...Menu.categoriesOf(foodProvider.foods)];

    // A category from the home screen may have disappeared after a refresh.
    if (!categories.any((c) => c.toLowerCase() == _category.toLowerCase())) {
      _category = Menu.allCategories;
    }

    final meals = _visibleMeals(foodProvider.foods);

    return Scaffold(
      backgroundColor: const Color(0xFFF8F8F8),
      appBar: AppBar(
        title: const Text('Explore Menu'),
        backgroundColor: Colors.white,
        foregroundColor: AppColors.textPrimary,
        elevation: 0,
        actions: [
          PopupMenuButton<_MealSort>(
            tooltip: 'Sort',
            icon: const Icon(Icons.sort_rounded),
            initialValue: _sort,
            onSelected: (sort) => setState(() => _sort = sort),
            itemBuilder: (context) => [
              for (final entry in _sortLabels.entries)
                PopupMenuItem(value: entry.key, child: Text(entry.value)),
            ],
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppColors.primary,
        onRefresh: () => context.read<FoodProvider>().fetchFoods(),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
          children: [
            TextField(
              controller: _searchController,
              onChanged: (value) => setState(() => _query = value),
              decoration: InputDecoration(
                hintText: 'Search meals',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: _query.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'Clear search',
                        icon: const Icon(Icons.close_rounded),
                        onPressed: () {
                          _searchController.clear();
                          setState(() => _query = '');
                        },
                      ),
                filled: true,
                fillColor: Colors.white,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(16),
                  borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(16),
                  borderSide: const BorderSide(color: Color(0xFFE5E7EB)),
                ),
              ),
            ),
            const SizedBox(height: 16),
            SizedBox(
              height: 40,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: categories.length,
                separatorBuilder: (_, _) => const SizedBox(width: 8),
                itemBuilder: (context, index) {
                  final category = categories[index];
                  final selected = category.toLowerCase() == _category.toLowerCase();

                  return ChoiceChip(
                    label: Text(category),
                    avatar: Icon(
                      Menu.iconFor(category),
                      size: 18,
                      color: selected ? Colors.white : AppColors.primary,
                    ),
                    selected: selected,
                    showCheckmark: false,
                    selectedColor: AppColors.primary,
                    labelStyle: TextStyle(
                      color: selected ? Colors.white : AppColors.textPrimary,
                      fontWeight: FontWeight.w600,
                    ),
                    onSelected: (_) => setState(() => _category = category),
                  );
                },
              ),
            ),
            const SizedBox(height: 12),
            if (!foodProvider.isLoading || foodProvider.foods.isNotEmpty)
              Text(
                '${meals.length} ${meals.length == 1 ? 'meal' : 'meals'} · ${_sortLabels[_sort]}',
                style: const TextStyle(color: AppColors.textSecondary),
              ),
            const SizedBox(height: 12),
            _buildResults(foodProvider, meals),
          ],
        ),
      ),
    );
  }

  Widget _buildResults(FoodProvider foodProvider, List<Map<String, dynamic>> meals) {
    if (foodProvider.isLoading && foodProvider.foods.isEmpty) {
      return const Padding(
        padding: EdgeInsets.all(40),
        child: Center(child: CircularProgressIndicator(color: AppColors.primary)),
      );
    }

    if (foodProvider.errorMessage != null && foodProvider.foods.isEmpty) {
      return Column(
        children: [
          const SizedBox(height: 40),
          const Text('Unable to load meals.'),
          const SizedBox(height: 10),
          ElevatedButton(
            onPressed: () => context.read<FoodProvider>().fetchFoods(),
            child: const Text('Try Again'),
          ),
        ],
      );
    }

    if (meals.isEmpty) {
      final filtered = _query.isNotEmpty || _category != Menu.allCategories;

      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 40),
        child: Column(
          children: [
            const Icon(Icons.restaurant_menu_rounded, size: 48, color: AppColors.primary),
            const SizedBox(height: 12),
            Text(
              filtered ? 'No meals match your search.' : 'No meals available right now.',
              style: const TextStyle(color: AppColors.textSecondary),
            ),
            if (filtered)
              TextButton(onPressed: _clearFilters, child: const Text('Show All Meals')),
          ],
        ),
      );
    }

    return MealGrid(meals: meals);
  }
}
