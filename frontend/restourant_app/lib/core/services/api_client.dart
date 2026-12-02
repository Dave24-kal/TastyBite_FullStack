import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

import '../config/api_config.dart';

/// An error from the TastyBite API, with a message that is safe to show
/// to the user.
class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException(this.message, {this.statusCode});

  bool get isUnauthorized => statusCode == 401;

  @override
  String toString() => message;
}

/// Small helper for JSON requests to the backend.
///
/// Adds the saved JWT, applies a timeout, decodes JSON, and turns error
/// responses (including FastAPI validation errors) into [ApiException].
class ApiClient {
  ApiClient._();

  static final ApiClient instance = ApiClient._();

  /// Called when the server rejects the saved token (it expired or the
  /// account was disabled). main.dart signs the user out and returns them to
  /// the welcome screen.
  static VoidCallback? onSessionExpired;

  /// Lets services that make their own HTTP calls report an expired session.
  static void reportSessionExpired() => onSessionExpired?.call();

  static const Duration _timeout = Duration(seconds: 15);
  final FlutterSecureStorage _secureStorage = const FlutterSecureStorage();

  Future<dynamic> get(String path, {bool auth = true}) =>
      _send('GET', path, auth: auth);

  Future<dynamic> post(String path, {Object? body, bool auth = true}) =>
      _send('POST', path, body: body, auth: auth);

  Future<dynamic> put(String path, {Object? body, bool auth = true}) =>
      _send('PUT', path, body: body, auth: auth);

  Future<dynamic> patch(String path, {Object? body, bool auth = true}) =>
      _send('PATCH', path, body: body, auth: auth);

  Future<dynamic> delete(String path, {bool auth = true}) =>
      _send('DELETE', path, auth: auth);

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    required bool auth,
  }) async {
    final headers = <String, String>{
      'Accept': 'application/json',
      if (body != null) 'Content-Type': 'application/json',
    };

    if (auth) {
      final token = await _secureStorage.read(key: 'access_token');

      if (token == null || token.isEmpty) {
        throw ApiException('Please sign in to continue.', statusCode: 401);
      }

      headers['Authorization'] = 'Bearer $token';
    }

    final request = http.Request(method, Uri.parse('${ApiConfig.baseUrl}$path'))
      ..headers.addAll(headers);

    if (body != null) {
      request.body = jsonEncode(body);
    }

    final http.Response response;

    try {
      final streamed = await request.send().timeout(_timeout);
      response = await http.Response.fromStream(streamed).timeout(_timeout);
    } on TimeoutException {
      throw ApiException('The request timed out. Please try again.');
    } catch (e) {
      debugPrint('$method $path failed: $e');
      throw ApiException(
        'Could not connect to the server. Please check your connection.',
      );
    }

    debugPrint('$method $path -> ${response.statusCode}');

    dynamic data;
    if (response.body.isNotEmpty) {
      try {
        data = jsonDecode(response.body);
      } catch (_) {
        data = null;
      }
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return data;
    }

    if (auth && response.statusCode == 401) {
      reportSessionExpired();
    }

    throw ApiException(
      _errorMessage(response.statusCode, data),
      statusCode: response.statusCode,
    );
  }

  String _errorMessage(int statusCode, dynamic data) {
    if (statusCode == 401) {
      return 'Your session has expired. Please sign in again.';
    }

    if (data is Map && data['detail'] != null) {
      final detail = data['detail'];

      if (detail is String) {
        return detail;
      }

      // FastAPI validation errors: [{"msg": "Value error, ...", ...}]
      if (detail is List && detail.isNotEmpty) {
        return detail
            .map((error) => error is Map ? error['msg']?.toString() ?? '' : '$error')
            .map((message) => message.replaceFirst('Value error, ', ''))
            .where((message) => message.isNotEmpty)
            .join('\n');
      }
    }

    if (statusCode >= 500) {
      return 'The server encountered a problem. Please try again.';
    }

    return 'Something went wrong (error $statusCode). Please try again.';
  }
}
