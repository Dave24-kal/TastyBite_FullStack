import 'api_client.dart';

/// Profile and password changes for the signed-in user.
class AccountService {
  final ApiClient _api = ApiClient.instance;

  /// Updates name and/or phone. Returns the updated user.
  Future<Map<String, dynamic>> updateProfile({
    String? fullName,
    String? phone,
  }) async {
    final data = await _api.patch('/auth/me', body: {
      if (fullName != null) 'full_name': fullName.trim(),
      if (phone != null) 'phone': phone.trim(),
    });

    return Map<String, dynamic>.from(data as Map);
  }

  /// Changes the password. [currentPassword] may be null only for accounts
  /// that have no password yet (Google sign-in).
  Future<void> changePassword({
    String? currentPassword,
    required String newPassword,
  }) async {
    await _api.post('/auth/change-password', body: {
      'current_password': ?currentPassword,
      'new_password': newPassword,
    });
  }
}
