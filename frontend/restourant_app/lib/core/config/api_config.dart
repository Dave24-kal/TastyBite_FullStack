class ApiConfig {
  static const String baseUrl = 'http://localhost:8000';

  /// Photos uploaded through the admin dashboard are stored as paths like
  /// "/uploads/foods/abc.jpg" (so they work whatever address the app uses to
  /// reach the server). Turn those into full URLs; leave others unchanged.
  static String resolveImageUrl(String? url) {
    if (url == null || url.isEmpty) return '';
    return url.startsWith('/') ? '$baseUrl$url' : url;
  }
}
