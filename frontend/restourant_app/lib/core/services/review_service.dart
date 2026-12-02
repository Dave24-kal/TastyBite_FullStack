import 'api_client.dart';

class ReviewService {
  final ApiClient _api = ApiClient.instance;

  /// Public: {average_rating, review_count, reviews: [...]} for a food.
  Future<Map<String, dynamic>> getFoodReviews(int foodId) async {
    final data = await _api.get('/foods/$foodId/reviews', auth: false);
    return Map<String, dynamic>.from(data as Map);
  }

  /// The signed-in user's own reviews.
  Future<List<Map<String, dynamic>>> getMyReviews() async {
    final data = await _api.get('/reviews/mine');
    return (data as List)
        .map((review) => Map<String, dynamic>.from(review as Map))
        .toList();
  }

  /// Creates or updates the user's review of a food.
  Future<Map<String, dynamic>> submitReview({
    required int foodId,
    required int rating,
    String? comment,
  }) async {
    final data = await _api.put('/foods/$foodId/reviews', body: {
      'rating': rating,
      'comment': comment,
    });
    return Map<String, dynamic>.from(data as Map);
  }

  Future<void> deleteReview(int foodId) => _api.delete('/foods/$foodId/reviews');
}
