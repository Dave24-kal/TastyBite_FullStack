import 'package:flutter/material.dart';

import '../core/services/api_client.dart';
import '../core/services/review_service.dart';
import '../core/theme/app_colors.dart';
import 'rating_stars.dart';

/// Bottom sheet to rate a meal 1-5 stars with an optional comment.
/// [existing] pre-fills the user's earlier review (they can update it).
/// Returns the saved review, or null if cancelled.
Future<Map<String, dynamic>?> showRateMealSheet(
  BuildContext context, {
  required int foodId,
  required String foodName,
  Map<String, dynamic>? existing,
}) {
  return showModalBottomSheet<Map<String, dynamic>>(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (_) => _RateMealSheet(
      foodId: foodId,
      foodName: foodName,
      existing: existing,
    ),
  );
}

class _RateMealSheet extends StatefulWidget {
  const _RateMealSheet({
    required this.foodId,
    required this.foodName,
    this.existing,
  });

  final int foodId;
  final String foodName;
  final Map<String, dynamic>? existing;

  @override
  State<_RateMealSheet> createState() => _RateMealSheetState();
}

class _RateMealSheetState extends State<_RateMealSheet> {
  final ReviewService _service = ReviewService();
  late final TextEditingController _commentController;
  late int _rating;
  bool _isSaving = false;

  static const List<String> _ratingLabels = [
    'Tap a star to rate',
    'Poor',
    'Fair',
    'Good',
    'Very good',
    'Excellent',
  ];

  @override
  void initState() {
    super.initState();
    _rating = (widget.existing?['rating'] as num?)?.toInt() ?? 0;
    _commentController = TextEditingController(
      text: widget.existing?['comment']?.toString() ?? '',
    );
  }

  @override
  void dispose() {
    _commentController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() => _isSaving = true);

    try {
      final review = await _service.submitReview(
        foodId: widget.foodId,
        rating: _rating,
        comment: _commentController.text,
      );
      if (mounted) Navigator.pop(context, review);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _isSaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message), backgroundColor: AppColors.error),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            widget.existing == null ? 'Rate your meal' : 'Update your review',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 4),
          Text(
            widget.foodName,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.textSecondary),
          ),
          const SizedBox(height: 12),
          StarRatingInput(
            value: _rating,
            onChanged: (value) => setState(() => _rating = value),
          ),
          Text(
            _ratingLabels[_rating],
            textAlign: TextAlign.center,
            style: const TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _commentController,
            maxLines: 3,
            maxLength: 1000,
            textCapitalization: TextCapitalization.sentences,
            decoration: const InputDecoration(
              labelText: 'Comment (optional)',
              hintText: 'What did you like? What could be better?',
              border: OutlineInputBorder(),
              alignLabelWithHint: true,
            ),
          ),
          const SizedBox(height: 8),
          SizedBox(
            height: 52,
            child: ElevatedButton(
              onPressed: _rating == 0 || _isSaving ? null : _submit,
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.primary,
                foregroundColor: AppColors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              child: _isSaving
                  ? const SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(
                        strokeWidth: 2.5,
                        color: AppColors.white,
                      ),
                    )
                  : const Text(
                      'Submit Review',
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                    ),
            ),
          ),
        ],
      ),
    );
  }
}
