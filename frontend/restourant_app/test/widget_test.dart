import 'package:flutter_test/flutter_test.dart';

import 'package:restourant_app/core/utils/menu.dart';
import 'package:restourant_app/core/utils/validators.dart';

void main() {
  group('Validators.phone', () {
    test('accepts Ethiopian mobile numbers', () {
      expect(Validators.phone('0912345678'), isNull);
      expect(Validators.phone('+251912345678'), isNull);
      expect(Validators.phone('912345678'), isNull);
    });

    test('rejects other numbers', () {
      expect(Validators.phone(''), isNotNull);
      expect(Validators.phone('1234567890'), isNotNull);
      expect(Validators.phone('091234'), isNotNull);
    });
  });

  group('Validators.strongPassword', () {
    test('requires upper, lower, digit and symbol', () {
      expect(Validators.strongPassword('Password1!'), isNull);
      expect(Validators.strongPassword('password1!'), isNotNull);
      expect(Validators.strongPassword('PASSWORD1!'), isNotNull);
      expect(Validators.strongPassword('Password!!'), isNotNull);
      expect(Validators.strongPassword('Password12'), isNotNull);
      expect(Validators.strongPassword('Pa1!'), isNotNull);
    });
  });

  group('Menu', () {
    final foods = <Map<String, dynamic>>[
      {'name': 'Cheese Burger', 'category': 'Burgers', 'price': '250', 'average_rating': 4.0, 'review_count': 3},
      {'name': 'Doro Wat', 'category': 'ethiopian', 'price': '400', 'average_rating': 4.8, 'review_count': 10},
      {'name': 'Tibs', 'category': 'Ethiopian', 'price': '350', 'average_rating': null, 'review_count': 0},
    ];

    test('lists each category once, case-insensitively', () {
      expect(Menu.categoriesOf(foods), ['Burgers', 'ethiopian']);
    });

    test('filters by category and search text', () {
      expect(Menu.filter(foods, category: 'Ethiopian').length, 2);
      expect(Menu.filter(foods, query: 'burger').single['name'], 'Cheese Burger');
      expect(Menu.filter(foods).length, 3);
    });

    test('sorts best rated first', () {
      final sorted = [...foods]..sort(Menu.byPopularity);
      expect(sorted.map((f) => f['name']), ['Doro Wat', 'Cheese Burger', 'Tibs']);
    });
  });
}
