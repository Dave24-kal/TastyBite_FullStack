import 'package:flutter/material.dart';

const Color _starColor = Color(0xFFFFB300);

/// Read-only stars for a 0-5 rating (supports half stars).
class RatingStars extends StatelessWidget {
  const RatingStars({super.key, required this.rating, this.size = 16});

  final double rating;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(5, (index) {
        final value = rating - index;
        final icon = value >= 0.75
            ? Icons.star_rounded
            : value >= 0.25
                ? Icons.star_half_rounded
                : Icons.star_outline_rounded;
        return Icon(icon, size: size, color: _starColor);
      }),
    );
  }
}

/// "★ 4.5 (12)" — compact rating for food cards. Shows nothing when the
/// food has no reviews yet.
class RatingBadge extends StatelessWidget {
  const RatingBadge({super.key, required this.food, this.fontSize = 12});

  final Map<String, dynamic> food;
  final double fontSize;

  @override
  Widget build(BuildContext context) {
    final average = (food['average_rating'] as num?)?.toDouble();
    final count = (food['review_count'] as num?)?.toInt() ?? 0;

    if (average == null || count == 0) {
      return const SizedBox.shrink();
    }

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.star_rounded, size: fontSize + 3, color: _starColor),
        const SizedBox(width: 2),
        Text(
          '${average.toStringAsFixed(1)} ($count)',
          style: TextStyle(fontSize: fontSize, fontWeight: FontWeight.w600),
        ),
      ],
    );
  }
}

/// Tappable 1-5 star picker.
class StarRatingInput extends StatelessWidget {
  const StarRatingInput({
    super.key,
    required this.value,
    required this.onChanged,
    this.size = 36,
  });

  final int value;
  final ValueChanged<int> onChanged;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: List.generate(5, (index) {
        final star = index + 1;
        return IconButton(
          tooltip: '$star star${star == 1 ? '' : 's'}',
          iconSize: size,
          onPressed: () => onChanged(star),
          icon: Icon(
            star <= value ? Icons.star_rounded : Icons.star_outline_rounded,
            color: _starColor,
          ),
        );
      }),
    );
  }
}
