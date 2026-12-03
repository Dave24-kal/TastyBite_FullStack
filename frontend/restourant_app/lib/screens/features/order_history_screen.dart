import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/services/api_client.dart';
import '../../core/services/order_service.dart';
import '../../core/services/review_service.dart';
import '../../core/theme/app_colors.dart';
import '../../providers/cart_provider.dart';
import '../../providers/food_provider.dart';
import '../../widgets/rate_meal_sheet.dart';
import 'cart_screen.dart';

class OrderHistoryScreen extends StatefulWidget {
  const OrderHistoryScreen({super.key});

  @override
  State<OrderHistoryScreen> createState() =>
      _OrderHistoryScreenState();
}

class _OrderHistoryScreenState extends State<OrderHistoryScreen> {
  final OrderService _orderService = OrderService();
  final ReviewService _reviewService = ReviewService();

  List<Map<String, dynamic>> _orders = [];

  /// The user's existing reviews by food id (to pre-fill "Rate" forms).
  Map<int, Map<String, dynamic>> _myReviews = {};

  /// Order ids with a cancel / re-order request in progress.
  final Set<int> _busyOrderIds = {};

  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadOrders();
  }

  Future<void> _loadMyReviews() async {
    try {
      final reviews = await _reviewService.getMyReviews();
      if (!mounted) return;
      setState(() {
        _myReviews = {
          for (final review in reviews) (review['food_id'] as num).toInt(): review,
        };
      });
    } on ApiException catch (e) {
      // Not critical: the Rate button still works without pre-filling.
      debugPrint('Could not load my reviews: ${e.message}');
    }
  }

  static String _paymentLabel(dynamic method) {
    switch (method) {
      case 'cash_on_delivery':
      case null:
        return 'Cash on delivery';
      default:
        return method.toString();
    }
  }

  void _showMessage(String message, {bool isError = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError ? AppColors.error : null,
      ),
    );
  }

  Future<void> _cancelOrder(Map<String, dynamic> order) async {
    final orderId = (order['id'] as num).toInt();

    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Cancel this order?'),
        content: Text('Order #$orderId will be cancelled.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Keep Order'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text(
              'Cancel Order',
              style: TextStyle(color: AppColors.error),
            ),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) return;

    setState(() => _busyOrderIds.add(orderId));

    try {
      final updated = await _orderService.cancelOrder(orderId);
      if (!mounted) return;
      setState(() {
        _orders = [
          for (final o in _orders) (o['id'] == order['id']) ? updated : o,
        ];
      });
      _showMessage('Order #$orderId was cancelled.');
    } on OrderException catch (e) {
      if (!mounted) return;
      _showMessage(e.message, isError: true);
      // The status probably changed on the server (e.g. confirmed).
      _loadOrders();
    } finally {
      if (mounted) setState(() => _busyOrderIds.remove(orderId));
    }
  }

  /// Puts this order's items back in the cart, at today's prices.
  /// Items that are no longer on the menu are skipped.
  Future<void> _orderAgain(Map<String, dynamic> order) async {
    final orderId = (order['id'] as num).toInt();
    final foodProvider = context.read<FoodProvider>();
    final cartProvider = context.read<CartProvider>();

    setState(() => _busyOrderIds.add(orderId));

    // Make sure we have the current menu (prices / availability).
    if (foodProvider.foods.isEmpty) {
      await foodProvider.fetchFoods();
    }

    if (!mounted) return;
    setState(() => _busyOrderIds.remove(orderId));

    final menu = {
      for (final food in foodProvider.foods) (food['id'] as num).toInt(): food,
    };

    final items = order['items'] is List ? order['items'] as List : const [];
    var added = 0;
    final skipped = <String>[];

    for (final item in items.whereType<Map>()) {
      final foodId = (item['food_id'] as num).toInt();
      final food = menu[foodId];
      final quantity = (item['quantity'] as num?)?.toInt() ?? 1;

      if (food == null) {
        skipped.add(item['food_name']?.toString() ?? 'An item');
        continue;
      }

      cartProvider.addToCart(meal: food, quantity: quantity);
      added++;
    }

    if (added == 0) {
      _showMessage(
        'None of these meals are available right now.',
        isError: true,
      );
      return;
    }

    final skippedNote = skipped.isEmpty
        ? ''
        : '\nNot available anymore: ${skipped.join(', ')}.';

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Items added to your cart.$skippedNote'),
        duration: Duration(seconds: skipped.isEmpty ? 3 : 6),
        action: SnackBarAction(
          label: 'VIEW CART',
          onPressed: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => const CartScreen()),
          ),
        ),
      ),
    );
  }

  Future<void> _rate(Map item) async {
    final foodId = (item['food_id'] as num).toInt();

    final review = await showRateMealSheet(
      context,
      foodId: foodId,
      foodName: item['food_name']?.toString() ?? 'Meal',
      existing: _myReviews[foodId],
    );

    if (review == null || !mounted) return;

    if (identical(review, reviewRemoved)) {
      setState(() => _myReviews = {..._myReviews}..remove(foodId));
      _showMessage('Your review was removed.');
    } else {
      setState(() => _myReviews = {..._myReviews, foodId: review});
      _showMessage('Thanks for your review!');
    }
    // The menu's star ratings are now out of date.
    context.read<FoodProvider>().fetchFoods();
  }

  Future<void> _loadOrders() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final orders = await _orderService.getMyOrders();

      if (!mounted) return;

      setState(() {
        _orders = orders;
        _isLoading = false;
      });

      if (orders.any((order) => order['status'] == 'delivered')) {
        _loadMyReviews();
      }
    } on OrderException catch (error) {
      if (!mounted) return;

      setState(() {
        _errorMessage = error.message;
        _isLoading = false;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        _errorMessage = 'Something went wrong. Please try again.';
        _isLoading = false;
      });

      debugPrint('Order history error: $error');
    }
  }

  String _formatDate(dynamic value) {
    if (value == null) {
      return 'Date unavailable';
    }

    try {
      final date = DateTime.parse(value.toString()).toLocal();

      final day = date.day.toString().padLeft(2, '0');
      final month = date.month.toString().padLeft(2, '0');
      final year = date.year.toString();

      final hour = date.hour.toString().padLeft(2, '0');
      final minute = date.minute.toString().padLeft(2, '0');

      return '$day/$month/$year at $hour:$minute';
    } catch (_) {
      return 'Date unavailable';
    }
  }

  String _formatAmount(dynamic value) {
    final amount = double.tryParse(value.toString());

    if (amount == null) {
      return 'Unavailable';
    }

    return amount.toStringAsFixed(2);
  }

  Color _statusColor(String status) {
  switch (status.toLowerCase()) {
    case 'delivered':
      return Colors.green;
    case 'cancelled':
      return Colors.red;
    case 'confirmed':
      return Colors.blue;
    case 'preparing':
      return Colors.deepPurple;
    case 'ready':
      return Colors.teal;
    case 'pending':
      return Colors.orange;
    default:
      return Colors.grey;
  }
}

  Widget _buildEmptyState() {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      children: [
        SizedBox(
          height: MediaQuery.of(context).size.height * 0.25,
        ),
        const Icon(
          Icons.receipt_long_outlined,
          size: 80,
          color: Colors.grey,
        ),
        const SizedBox(height: 16),
        const Center(
          child: Text(
            'No orders yet',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
        ),
        const SizedBox(height: 8),
        const Center(
          child: Text(
            'Your orders will appear here.',
          ),
        ),
      ],
    );
  }

  Widget _buildErrorState() {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      children: [
        SizedBox(
          height: MediaQuery.of(context).size.height * 0.25,
        ),
        const Icon(
          Icons.error_outline,
          size: 64,
          color: Colors.red,
        ),
        const SizedBox(height: 16),
        Center(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 24),
            child: Text(
              _errorMessage ?? 'Unable to load your orders.',
              textAlign: TextAlign.center,
            ),
          ),
        ),
        const SizedBox(height: 16),
        Center(
          child: ElevatedButton(
            onPressed: _loadOrders,
            child: const Text('Try Again'),
          ),
        ),
      ],
    );
  }

  Widget _buildOrderCard(Map<String, dynamic> order) {
    final orderId = order['id'];
    final status = (order['status'] ?? 'unknown').toString();
    final items = order['items'] is List
        ? order['items'] as List
        : <dynamic>[];
    final firstFoodName = items.isNotEmpty && items.first is Map
        ? (items.first['food_name'] ?? 'Unknown food').toString()
        : 'Order #$orderId';

    final orderTitle = items.length > 1
        ? '$firstFoodName + ${items.length - 1} more'
        : firstFoodName; 

    return Card(
      margin: const EdgeInsets.only(
        left: 16,
        right: 16,
        bottom: 12,
      ),
      child: ExpansionTile(
        leading: CircleAvatar(
          backgroundColor:
              Theme.of(context).colorScheme.primaryContainer,
          child: Icon(
            Icons.receipt_long,
            color: Theme.of(context).colorScheme.onPrimaryContainer,
          ),
        ),
        title: Text(
            orderTitle,
            style: const TextStyle(
            fontWeight: FontWeight.bold,
            ),
          ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(_formatDate(order['created_at'])),
              const SizedBox(height: 6),
              Text(
                status.toUpperCase(),
                style: TextStyle(
                  color: _statusColor(status),
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'ETB ${_formatAmount(order['total_amount'])}',
                style: const TextStyle(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
        children: [
          const Divider(height: 1),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Delivery Information',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Name: ${order['customer_name'] ?? 'Unavailable'}',
                ),
                Text(
                  'Phone: ${order['customer_phone'] ?? 'Unavailable'}',
                ),
                Text(
                  'Address: ${order['delivery_address'] ?? 'Unavailable'}',
                ),
                Text(
                  'Payment: ${_paymentLabel(order['payment_method'])}',
                ),
                if (order['rider'] is Map)
                  Text(
                    'Rider: ${order['rider']['full_name']} · ${order['rider']['phone']}',
                  ),
                const SizedBox(height: 20),
                const Text(
                  'Ordered Items',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 8),
                if (items.isEmpty)
                  const Text('No item details available.')
                else
                  for (final item in items)
                    if (item is Map)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Row(
                          children: [
                            Expanded(
                              child: Text(
                                '${item['food_name'] ?? 'Unknown food'}'
                                ' × ${item['quantity'] ?? 0}',
                              ),
                            ),
                            Text(
                              'ETB ${_formatAmount(item['unit_price'])}',
                            ),
                            if (status == 'delivered')
                              _buildRateButton(item),
                          ],
                        ),
                      ),
                const SizedBox(height: 12),
                _buildOrderActions(order, status),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRateButton(Map item) {
    final foodId = (item['food_id'] as num).toInt();
    final myRating = (_myReviews[foodId]?['rating'] as num?)?.toInt();

    return TextButton.icon(
      onPressed: () => _rate(item),
      style: TextButton.styleFrom(
        foregroundColor: AppColors.primary,
        visualDensity: VisualDensity.compact,
      ),
      icon: Icon(
        myRating == null ? Icons.star_outline_rounded : Icons.star_rounded,
        size: 18,
        color: const Color(0xFFFFB300),
      ),
      label: Text(myRating == null ? 'Rate' : '$myRating/5'),
    );
  }

  Widget _buildOrderActions(Map<String, dynamic> order, String status) {
    final isBusy = _busyOrderIds.contains((order['id'] as num).toInt());

    return Row(
      children: [
        Expanded(
          child: OutlinedButton.icon(
            onPressed: isBusy ? null : () => _orderAgain(order),
            icon: const Icon(Icons.replay_rounded),
            label: const Text('Order Again'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.primary,
              side: const BorderSide(color: AppColors.primary),
            ),
          ),
        ),
        if (status == 'pending') ...[
          const SizedBox(width: 12),
          Expanded(
            child: OutlinedButton.icon(
              onPressed: isBusy ? null : () => _cancelOrder(order),
              icon: isBusy
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.close_rounded),
              label: const Text('Cancel Order'),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppColors.error,
                side: const BorderSide(color: AppColors.error),
              ),
            ),
          ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('My Orders'),
        centerTitle: true,
        actions: [
          IconButton(
            onPressed: _isLoading ? null : _loadOrders,
            tooltip: 'Refresh orders',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(),
            )
          : RefreshIndicator(
              onRefresh: _loadOrders,
              child: _errorMessage != null
                  ? _buildErrorState()
                  : _orders.isEmpty
                      ? _buildEmptyState()
                      : ListView.builder(
                          physics:
                              const AlwaysScrollableScrollPhysics(),
                          padding: const EdgeInsets.only(top: 16),
                          itemCount: _orders.length,
                          itemBuilder: (context, index) {
                            return _buildOrderCard(_orders[index]);
                          },
                        ),
            ),
    );
  }
}