import 'api_client.dart';

/// The signed-in user's saved delivery addresses.
class AddressService {
  final ApiClient _api = ApiClient.instance;

  /// Saved addresses, default first.
  Future<List<Map<String, dynamic>>> getAddresses() async {
    final data = await _api.get('/addresses/');
    return (data as List)
        .map((address) => Map<String, dynamic>.from(address as Map))
        .toList();
  }

  Future<Map<String, dynamic>> addAddress({
    required String label,
    required String address,
    bool isDefault = false,
  }) async {
    final data = await _api.post('/addresses/', body: {
      'label': label.trim(),
      'address': address.trim(),
      'is_default': isDefault,
    });
    return Map<String, dynamic>.from(data as Map);
  }

  Future<Map<String, dynamic>> updateAddress(
    int id, {
    String? label,
    String? address,
    bool? isDefault,
  }) async {
    final data = await _api.patch('/addresses/$id', body: {
      if (label != null) 'label': label.trim(),
      if (address != null) 'address': address.trim(),
      'is_default': ?isDefault,
    });
    return Map<String, dynamic>.from(data as Map);
  }

  Future<void> deleteAddress(int id) => _api.delete('/addresses/$id');
}
