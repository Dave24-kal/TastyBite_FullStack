import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/services/address_service.dart';
import '../../core/services/api_client.dart';
import '../../core/services/order_service.dart';
import '../../providers/auth_provider.dart';
import '../../providers/cart_provider.dart';

class CheckoutScreen extends StatefulWidget {
  const CheckoutScreen({super.key});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  final _formKey = GlobalKey<FormState>();
  final OrderService _orderService = OrderService();
  bool _isSubmitting = false;

  final _nameController = TextEditingController();
  final _phoneController = TextEditingController();
  final _addressController = TextEditingController();

  final AddressService _addressService = AddressService();
  List<Map<String, dynamic>> _savedAddresses = [];
  bool _saveAddress = true;

  /// True when the typed address isn't one of the saved ones.
  bool get _isNewAddress {
    final typed = _addressController.text.trim();
    return typed.length >= 5 &&
        !_savedAddresses.any((a) => a['address'].toString() == typed);
  }

  @override
  void initState() {
    super.initState();

    // Pre-fill from the profile so returning customers don't retype.
    final user = context.read<AuthProvider>().currentUser;
    _nameController.text = user?['full_name']?.toString() ?? '';
    _phoneController.text = user?['phone']?.toString() ?? '';

    _loadSavedAddresses();
  }

  Future<void> _loadSavedAddresses() async {
    try {
      final addresses = await _addressService.getAddresses();
      if (!mounted) return;

      setState(() {
        _savedAddresses = addresses;
        // Addresses come default-first; use it if nothing is typed yet.
        if (addresses.isNotEmpty && _addressController.text.trim().isEmpty) {
          _addressController.text = addresses.first['address'].toString();
        }
      });
    } on ApiException catch (e) {
      // Checkout still works without saved addresses.
      debugPrint('Could not load saved addresses: ${e.message}');
    }
  }

  /// Saves a newly typed address after a successful order (best effort).
  Future<void> _saveNewAddressIfWanted(String address) async {
    if (!_saveAddress ||
        _savedAddresses.any((a) => a['address'].toString() == address)) {
      return;
    }

    try {
      await _addressService.addAddress(
        label: _savedAddresses.isEmpty ? 'Home' : 'Other',
        address: address,
      );
    } on ApiException catch (e) {
      debugPrint('Could not save address: ${e.message}');
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    _addressController.dispose();
    super.dispose();
  }

  Future<void> _placeOrder() async {
  if (!_formKey.currentState!.validate()) {
    return;
  }

  if (_isSubmitting) {
    return;
  }

  setState(() {
    _isSubmitting = true;
  });

  try {
    final cartProvider = context.read<CartProvider>();

    final order = await _orderService.createOrder(
      customerName: _nameController.text,
      customerPhone: _phoneController.text,
      deliveryAddress: _addressController.text,
      items: cartProvider.items,
    );

    if (!mounted) return;

    // Clear the cart only after the backend confirms success.
    cartProvider.clearCart();

    await _saveNewAddressIfWanted(_addressController.text.trim());

    if (!mounted) return;

    final orderId = order['id'];
    final totalAmount = order['total_amount'];

    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) {
        return AlertDialog(
          icon: const Icon(
            Icons.check_circle_outline,
            color: Colors.green,
            size: 56,
          ),
          title: const Text('Order Placed Successfully!'),
          content: Text(
            'Your order #$orderId has been received.\n\n'
            'Total: ETB $totalAmount',
          ),
          actions: [
            TextButton(
              onPressed: () {
                Navigator.of(dialogContext).pop();
              },
              child: const Text('Continue'),
            ),
          ],
        );
      },
    );
  } on OrderException catch (error) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(error.message),
        backgroundColor: Colors.red,
      ),
    );
  } catch (error) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          'Something went wrong while placing your order.',
        ),
        backgroundColor: Colors.red,
      ),
    );

    debugPrint('Checkout error: $error');
  } finally {
    if (mounted) {
      setState(() {
        _isSubmitting = false;
      });
    }
  }
}

  @override
  Widget build(BuildContext context) {
    final cartProvider = context.watch<CartProvider>();
    final items = cartProvider.items;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Checkout'),
        centerTitle: true,
      ),
      body: items.isEmpty
          ? const Center(
              child: Text('Your cart is empty.'),
            )
          : SafeArea(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(20),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Delivery Information',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      const SizedBox(height: 20),

                      TextFormField(
                        controller: _nameController,
                        decoration: const InputDecoration(
                          labelText: 'Full Name',
                          prefixIcon: Icon(Icons.person_outline),
                          border: OutlineInputBorder(),
                        ),
                        textCapitalization: TextCapitalization.words,
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Please enter your full name.';
                          }

                          return null;
                        },
                      ),

                      const SizedBox(height: 16),

                      TextFormField(
                        controller: _phoneController,
                        keyboardType: TextInputType.phone,
                        decoration: const InputDecoration(
                          labelText: 'Phone Number',
                          hintText: '09XXXXXXXX',
                          prefixIcon: Icon(Icons.phone_outlined),
                          border: OutlineInputBorder(),
                        ),
                        validator: (value) {
                          final phone = value?.trim() ?? '';

                          if (!RegExp(
                            r'^(\+251|0)?9\d{8}$',
                          ).hasMatch(phone)) {
                            return 'Enter a valid Ethiopian phone number.';
                          }

                          return null;
                        },
                      ),

                      const SizedBox(height: 16),

                      if (_savedAddresses.isNotEmpty) ...[
                        const Text(
                          'Saved addresses',
                          style: TextStyle(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final address in _savedAddresses)
                              ChoiceChip(
                                avatar: const Icon(
                                  Icons.location_on_outlined,
                                  size: 18,
                                ),
                                label: Text(address['label'].toString()),
                                selected: _addressController.text.trim() ==
                                    address['address'].toString(),
                                onSelected: (_) => setState(() {
                                  _addressController.text =
                                      address['address'].toString();
                                }),
                              ),
                          ],
                        ),
                        const SizedBox(height: 12),
                      ],

                      TextFormField(
                        controller: _addressController,
                        onChanged: (_) => setState(() {}),
                        maxLines: 3,
                        textCapitalization: TextCapitalization.sentences,
                        decoration: const InputDecoration(
                          labelText: 'Delivery Address',
                          hintText: 'Enter your delivery location',
                          prefixIcon: Icon(Icons.location_on_outlined),
                          border: OutlineInputBorder(),
                          alignLabelWithHint: true,
                        ),
                        validator: (value) {
                          if (value == null || value.trim().length < 5) {
                            return 'Please enter a complete delivery address.';
                          }

                          return null;
                        },
                      ),

                      if (_isNewAddress)
                        CheckboxListTile(
                          value: _saveAddress,
                          onChanged: (value) =>
                              setState(() => _saveAddress = value ?? false),
                          contentPadding: EdgeInsets.zero,
                          controlAffinity: ListTileControlAffinity.leading,
                          title: const Text('Save this address for next time'),
                        ),

                      const SizedBox(height: 28),

                      Text(
                        'Payment Method',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),

                      const SizedBox(height: 12),

                      // Cash on delivery is the only option until online
                      // payment is integrated on the backend.
                      const Card(
                        child: ListTile(
                          leading: Icon(Icons.payments_outlined),
                          title: Text('Cash on delivery'),
                          subtitle: Text('Pay the rider when your order arrives.'),
                          trailing: Icon(Icons.check_circle, color: Colors.green),
                        ),
                      ),

                      const SizedBox(height: 28),

                      Text(
                        'Order Summary',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),

                      const SizedBox(height: 12),

                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            children: [
                              for (final item in items)
                                Padding(
                                  padding: const EdgeInsets.only(
                                    bottom: 12,
                                  ),
                                  child: Row(
                                    children: [
                                      Expanded(
                                        child: Text(
                                          '${item['name']} × ${item['quantity']}',
                                        ),
                                      ),
                                      Text(
                                        'ETB ${(((item['price'] as num).toDouble()) * ((item['quantity'] as num).toInt())).toStringAsFixed(2)}',
                                      ),
                                    ],
                                  ),
                                ),

                              const Divider(),

                              Row(
                                mainAxisAlignment:
                                    MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text(
                                    'Total',
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                  Text(
                                    'ETB ${cartProvider.totalPrice.toStringAsFixed(2)}',
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.bold,
                                      color: Theme.of(context)
                                          .colorScheme
                                          .primary,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),

                      const SizedBox(height: 24),

                      SizedBox(
  width: double.infinity,
  child: ElevatedButton(
    onPressed: _isSubmitting ? null : _placeOrder,
    style: ElevatedButton.styleFrom(
      padding: const EdgeInsets.symmetric(
        vertical: 16,
      ),
    ),
    child: _isSubmitting
        ? const Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                ),
              ),
              SizedBox(width: 12),
              Text('Placing Order...'),
            ],
          )
        : const Text('Place Order'),
  ),
),
                    ],
                  ),
                ),
              ),
            ),
    );
  }
}
