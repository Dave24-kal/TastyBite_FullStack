import 'package:flutter/widgets.dart';

/// Non-web builds never show Google's rendered web button.
Widget buildGoogleWebButton() => const SizedBox.shrink();
