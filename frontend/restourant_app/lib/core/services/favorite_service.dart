import 'api_client.dart';

class FavoriteService {
  final ApiClient _api = ApiClient.instance;

  /// Favourite foods, newest first (may include unavailable foods).
  Future<List<Map<String, dynamic>>> getFavorites() async {
    final data = await _api.get('/favorites/');
    return (data as List)
        .map((food) => Map<String, dynamic>.from(food as Map))
        .toList();
  }

  Future<void> addFavorite(int foodId) => _api.put('/favorites/$foodId');

  Future<void> removeFavorite(int foodId) => _api.delete('/favorites/$foodId');
}
