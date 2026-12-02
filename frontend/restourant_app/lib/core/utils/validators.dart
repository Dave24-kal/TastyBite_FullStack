/// Form validators that mirror the backend's rules.
class Validators {
  Validators._();

  static final RegExp _ethiopianPhone = RegExp(r'^(\+251|0)?9\d{8}$');

  static String? phone(String? value) {
    final phone = value?.trim() ?? '';
    if (phone.isEmpty) return 'Please enter your phone number';
    if (!_ethiopianPhone.hasMatch(phone)) {
      return 'Enter a valid Ethiopian number (09XXXXXXXX or +2519XXXXXXXX)';
    }
    return null;
  }

  static String? fullName(String? value) {
    final name = value?.trim() ?? '';
    if (name.isEmpty) return 'Please enter your full name';
    if (name.length < 3) return 'Name must be at least 3 characters';
    if (name.length > 100) return 'Name must be at most 100 characters';
    return null;
  }

  /// Same rules as the backend: 8+ chars, upper, lower, digit, symbol.
  static String? strongPassword(String? value) {
    final password = value ?? '';
    if (password.isEmpty) return 'Please enter a password';
    if (password.length < 8) return 'Password must be at least 8 characters';
    if (!password.contains(RegExp(r'[A-Z]'))) {
      return 'Password must contain an uppercase letter';
    }
    if (!password.contains(RegExp(r'[a-z]'))) {
      return 'Password must contain a lowercase letter';
    }
    if (!password.contains(RegExp(r'[0-9]'))) {
      return 'Password must contain a number';
    }
    if (!password.contains(RegExp(r'[^A-Za-z0-9]'))) {
      return 'Password must contain a special character';
    }
    return null;
  }

  static String? address(String? value) {
    final address = value?.trim() ?? '';
    if (address.length < 5) return 'Please enter a complete delivery address';
    return null;
  }
}
