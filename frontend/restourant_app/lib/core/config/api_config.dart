class ApiConfig {
  /// Backend address. Defaults to a local server; for a phone or a deployed
  /// build pass it at build time, e.g.
  ///   flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  /// Photos uploaded through the admin dashboard are stored as paths like
  /// "/uploads/foods/abc.jpg" (so they work whatever address the app uses to
  /// reach the server). Turn those into full URLs; leave others unchanged.
  static String resolveImageUrl(String? url) {
    if (url == null || url.isEmpty) return '';
    return url.startsWith('/') ? '$baseUrl$url' : url;
  }
}
