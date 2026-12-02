import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../core/utils/validators.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/app_text_field.dart';

/// Change password, or — for Google-only accounts — set a first password
/// so the user can also sign in with email and password.
class ChangePasswordScreen extends StatefulWidget {
  const ChangePasswordScreen({super.key});

  @override
  State<ChangePasswordScreen> createState() => _ChangePasswordScreenState();
}

class _ChangePasswordScreenState extends State<ChangePasswordScreen> {
  final _formKey = GlobalKey<FormState>();
  final _currentController = TextEditingController();
  final _newController = TextEditingController();
  final _confirmController = TextEditingController();

  late final bool _hasPassword;
  bool _isHidden = true;
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    _hasPassword = context.read<AuthProvider>().hasPassword;
  }

  @override
  void dispose() {
    _currentController.dispose();
    _newController.dispose();
    _confirmController.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    FocusScope.of(context).unfocus();
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isSaving = true);

    final error = await context.read<AuthProvider>().changePassword(
          currentPassword: _hasPassword ? _currentController.text : null,
          newPassword: _newController.text,
        );

    if (!mounted) return;
    setState(() => _isSaving = false);

    final messenger = ScaffoldMessenger.of(context);
    if (error != null) {
      messenger.showSnackBar(
        SnackBar(content: Text(error), backgroundColor: AppColors.error),
      );
      return;
    }

    messenger.showSnackBar(
      SnackBar(
        content: Text(_hasPassword ? 'Password changed.' : 'Password set.'),
      ),
    );
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final title = _hasPassword ? 'Change Password' : 'Set Password';

    final visibilityToggle = IconButton(
      tooltip: _isHidden ? 'Show passwords' : 'Hide passwords',
      onPressed: () => setState(() => _isHidden = !_isHidden),
      icon: Icon(
        _isHidden ? Icons.visibility_off_outlined : Icons.visibility_outlined,
      ),
    );

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: Text(title),
        backgroundColor: Colors.white,
        foregroundColor: AppColors.textPrimary,
        elevation: 0,
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Form(
            key: _formKey,
            autovalidateMode: AutovalidateMode.onUserInteraction,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (!_hasPassword) ...[
                  const Text(
                    'You signed up with Google. Set a password if you also '
                    'want to sign in with your email and password.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      height: 1.4,
                    ),
                  ),
                  const SizedBox(height: 20),
                ],
                if (_hasPassword) ...[
                  _label('Current Password'),
                  AppTextField(
                    controller: _currentController,
                    hintText: 'Enter your current password',
                    prefixIcon: Icons.lock_outline_rounded,
                    obscureText: _isHidden,
                    suffixIcon: visibilityToggle,
                    textInputAction: TextInputAction.next,
                    validator: (value) => (value == null || value.isEmpty)
                        ? 'Please enter your current password'
                        : null,
                  ),
                  const SizedBox(height: 18),
                ],
                _label('New Password'),
                AppTextField(
                  controller: _newController,
                  hintText: 'Enter a new password',
                  prefixIcon: Icons.lock_reset_rounded,
                  obscureText: _isHidden,
                  suffixIcon: _hasPassword ? null : visibilityToggle,
                  textInputAction: TextInputAction.next,
                  validator: Validators.strongPassword,
                ),
                const Padding(
                  padding: EdgeInsets.only(top: 6, left: 4),
                  child: Text(
                    'At least 8 characters with an uppercase letter, a '
                    'lowercase letter, a number and a symbol.',
                    style: TextStyle(
                      fontSize: 12,
                      color: AppColors.textSecondary,
                    ),
                  ),
                ),
                const SizedBox(height: 18),
                _label('Confirm New Password'),
                AppTextField(
                  controller: _confirmController,
                  hintText: 'Re-enter the new password',
                  prefixIcon: Icons.lock_outline_rounded,
                  obscureText: _isHidden,
                  textInputAction: TextInputAction.done,
                  onFieldSubmitted: (_) => _save(),
                  validator: (value) => value != _newController.text
                      ? 'Passwords do not match'
                      : null,
                ),
                const SizedBox(height: 32),
                SizedBox(
                  height: 56,
                  child: ElevatedButton(
                    onPressed: _isSaving ? null : _save,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      foregroundColor: AppColors.white,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                    ),
                    child: _isSaving
                        ? const SizedBox(
                            width: 24,
                            height: 24,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.5,
                              color: AppColors.white,
                            ),
                          )
                        : Text(
                            title,
                            style: const TextStyle(
                              fontSize: 17,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _label(String text) => Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Text(
          text,
          style: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w600,
            color: AppColors.textPrimary,
          ),
        ),
      );
}
