import 'package:flutter/foundation.dart';

import '../core/services/api_client.dart';
import '../core/services/favorite_service.dart';

/// The signed-in user's favourite foods, shared by the home screen, meal
/// details and the Favourites screen.
class FavoritesProvider extends ChangeNotifier {
  final FavoriteService _service = FavoriteService();

  List<Map<String, dynamic>> _favorites = [];
  final Set<int> _ids = {};
  bool _isLoading = false;
  bool _loaded = false;
  String? _errorMessage;

  List<Map<String, dynamic>> get favorites => List.unmodifiable(_favorites);
  bool get isLoading => _isLoading;
  bool get loaded => _loaded;
  String? get errorMessage => _errorMessage;

  bool isFavorite(dynamic foodId) => _ids.contains(_toId(foodId));

  Future<void> load() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _favorites = await _service.getFavorites();
      _ids
        ..clear()
        ..addAll(_favorites.map((food) => _toId(food['id'])));
      _loaded = true;
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  /// Adds or removes [food]. Updates the UI immediately and rolls back if
  /// the server call fails. Returns null on success, else an error message.
  Future<String?> toggle(Map<String, dynamic> food) async {
    final id = _toId(food['id']);
    final wasFavorite = _ids.contains(id);

    _applyLocal(food, id, favorite: !wasFavorite);

    try {
      if (wasFavorite) {
        await _service.removeFavorite(id);
      } else {
        await _service.addFavorite(id);
      }
      return null;
    } on ApiException catch (e) {
      _applyLocal(food, id, favorite: wasFavorite);
      return e.message;
    }
  }

  /// Forget everything (on sign-out).
  void clear() {
    _favorites = [];
    _ids.clear();
    _loaded = false;
    _errorMessage = null;
    notifyListeners();
  }

  void _applyLocal(Map<String, dynamic> food, int id, {required bool favorite}) {
    if (favorite) {
      _ids.add(id);
      if (!_favorites.any((f) => _toId(f['id']) == id)) {
        _favorites = [Map<String, dynamic>.from(food), ..._favorites];
      }
    } else {
      _ids.remove(id);
      _favorites = _favorites.where((f) => _toId(f['id']) != id).toList();
    }
    notifyListeners();
  }

  static int _toId(dynamic value) =>
      value is int ? value : int.parse(value.toString());
}
