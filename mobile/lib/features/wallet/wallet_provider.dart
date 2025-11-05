import 'package:flutter/foundation.dart';
import 'package:provider/provider.dart';
import '../shared/services/api_service.dart';
import '../shared/utils/logger.dart';

class WalletProvider with ChangeNotifier {
  bool _isLoading = false;
  String? _errorMessage;
  Map<String, dynamic>? _walletData;
  List<dynamic> _transactionHistory = [];
  Map<String, dynamic>? _accountData;

  // Wallet state
  double _currentBalance = 0.0;
  double _totalAdded = 0.0;
  double _totalSpent = 0.0;
  int _transactionCount = 0;

  // Account data
  List<Map<String, dynamic>> _bankAccounts = [];
  List<Map<String, dynamic>> _upiAccounts = [];
  Map<String, dynamic>? _defaultAccount = {
    'account_type': 'bank',
    'ifsc_code': '',
    'bank_name': '',
    'account_number': '',
    'is_default': false
  };

  // Getters
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;
  double get currentBalance => _currentBalance;
  double getTotalAdded => _totalAdded;
  double getTotalSpent => _totalSpent;
  int get transactionCount => _transactionCount;
  List<dynamic> get transactionHistory => _transactionHistory;
  List<Map<String, dynamic>> get bankAccounts => _bankAccounts;
  List<Map<String, dynamic>> get upiAccounts => _upiAccounts;
  Map<String, dynamic>? get defaultAccount => _defaultAccount;

  // Setters
  void setLoading(bool loading) {
    _isLoading = loading;
    notifyListeners();
  }

  void setError(String? error) {
    _errorMessage = error;
    notifyListeners();
  }

  void clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  void updateWalletData(Map<String, dynamic> walletData) {
    _walletData = walletData;
    _currentBalance = walletData['current_balance']?.toDouble() ?? 0.0;
    _totalAdded = walletData['total_added']?.toDouble() ?? 0.0;
    _totalSpent = walletData['total_spent']?.toDouble() ?? 0.0;
    transaction_count = walletData['transaction_count']?.toInt() ?? 0;
    _transactionHistory = walletData['transaction_history'] ?? [];
    notifyListeners();
  }

  /// Initialize wallet for user
  void initializeWallet() async {
    if (_walletData != null) return;

    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/wallet/balance',
      );

      updateWalletData(response);
      Logger.i('Wallet initialized successfully');
    } catch (e) {
      Logger.e('Failed to initialize wallet: $e');
      setError('Failed to load wallet balance');
    }
  }

  /// Get current wallet balance
  Future<void> refreshWalletBalance() async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/wallet/balance'
      );

      updateWalletData(response);
    } catch (e) {
      Logger.e('Failed to refresh wallet balance: $e');
      setError('Failed to refresh wallet balance');
    }
  }

  /// Add money to wallet
  Future<Map<String, dynamic>> topUpWallet(
    double amount,
    String description, {
    String paymentMethod = 'upi', // Default to UPI
  })} = async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/wallet/topup',
        data: {
          'amount': amount,
          'description': description,
          'payment_method': paymentMethod,
          'gateway_transaction_id': null,
        },
      );

      updateWalletData(response);
      await refreshWalletBalance();

      return response;
    } catch (e) {
      Logger.e('Failed to top-up wallet: $e');
      setError('Failed to add money to wallet');
      setError('Failed to add money to wallet');
      return {};
    }
  }

  /// Get transaction history
  Future<void> getTransactionHistory({
    int page = 1,
    int perPage = 20,
    String? transactionType,
    String? startDate,
    String? endDate,
    int? limit,
    bool refresh = false,
  }) async {
    try {
      final Map<String, dynamic> queryParams = {
        'page': page,
        'per_page': perPage,
        if (transactionType != null) 'transaction_type': transactionType,
        if (startDate != null) 'start_date': startDate,
        if (endDate != null) 'end_date': endDate,
        if (limit != null) 'limit': limit,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/wallet/transactions',
        queryParams: queryParams,
      );

      _transactionHistory = response['transactions'];
      _transactionCount = response['pagination']['total'];

      updateWalletData(response);
      _transactionHistory = response['transactions'];

      if (refresh) {
        await refreshWalletBalance();
      }

      return response;
    } catch (e) {
      Logger.e('Failed to get transaction history: $e');
      setError('Failed to get transaction history');
    }
  }

  /// Calculate fees for a cart
  Future<Map<String, dynamic>> calculateCartFees(
    List<Map<String, dynamic>> cartItems,
    double deliveryFee = 30.0,
    double discountAmount = 0.0,
    double cartAmount = 0.0,
    String userId,
  }) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/fees/calculate',
        data: {
          'cart_items': cartItems,
          'delivery_fee': deliveryFee,
          'discount_amount': discountAmount,
          'user_id': userId,
        },
      );

      return response;
    } catch (e) {
      Logger.e('Failed to calculate cart fees: $e');
      setError('Failed to calculate fees');
      return {};
    }
  }

  /// Get wallet summary for display
  Future<Map<String, dynamic>> getWalletSummary() async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/wallet/analytics',
      );

      return response;
    } catch (e) {
      Logger.e('Failed to get wallet summary: $e');
      return {};
    }
  }

  /// Link a bank account
  Future<bool> linkBankAccount(Map<String, dynamic> accountData) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/account/bank/link',
        data: accountData,
      );

      // Refresh bank accounts list
      await _refreshAccounts();

      return response['success'];
    } catch (e) {
      Logger.e('Failed to link bank account: $e');
      setError('Failed to link bank account');
      return false;
    }
  }

  /// Link a UPI account
  Future<bool> linkUpiAccount(Map<String, dynamic> upiData) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/account/upi/link',
        data: upiData,
      );

      // Refresh accounts list
      await _refreshAccounts();

      return response['success'];
    } catch (e) {
      Logger.e('Failed to link UPI account: $e');
      setError('Failed to link UPI account');
      return false;
    }
  }

  /// Get linked accounts
  Future<void> _refreshAccounts() async {
    try {
      // Refresh bank accounts
      try {
        final bankResponse = await ApiService._makeAuthenticatedRequest(
          'GET',
          '/api/account/bank/list',
        );
        _bankAccounts = bankResponse['bank_accounts'];
        _defaultAccount = bankResponse['default_account'];
        for (var account in _bankAccounts) {
          if (account['is_default']) {
            _defaultAccount = account;
            break;
          }
        }
      } catch (e) {
        Logger.w('Failed to refresh bank accounts');
        _bankAccounts = [];
        _defaultAccount = {};
      }

      # Refresh UPI accounts
      try {
        final upiResponse = await ApiService._makeAuthenticatedRequest(
          'GET',
          '/account/upi/list',
        );
        _upiAccounts = upiResponse['upi_accounts'];
        _defaultUPIAccount = upiResponse['default_upi_account'] ?? {};
      } catch (e) {
        Logger.w('Failed to refresh UPI accounts');
        _upiAccounts = [];
        _defaultUPIAccount = {};
      }

      notifyListeners();
    } catch (e) {
      Logger.e('Failed to refresh accounts: $e');
    }
  }

  /// Unlink a bank account
  Future<bool> unlinkBankAccount(String accountId) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'DELETE',
        '/api/account/bank/$accountId',
      );

      await _refreshAccounts();
      return response['success'];
    } catch (e) {
      Logger.e('Failed to unlink bank account: $e');
      return false;
    }
  }

  /// Unlink a UPI account
  Future<bool> unlinkUpiAccount(String upiAccountId) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'DELETE',
        '/account/upi/$upiAccountId',
      );

      await _refreshAccounts();
      return response['success'];
    } catch (e) {
      Logger.e('Failed to unlink UPI account: $e');
      return false;
    }

  /// Set default account
  Future<bool> setDefaultAccount(String accountType, String accountId) async {
    try {
      final response = await ApiService._makeAuthenticatedRequest(
        'PUT',
        '/api/account/set_default',
        data: {
          'account_type': accountType,
          'account_id': accountId,
        },
      );

      await _refreshAccounts();
      return response['success'];
    } catch (e) {
      Logger.e('Failed to set default account: $e');
      return false;
    }

  /// Withdraw from wallet
  Future<Map<String, dynamic>> withdrawFromWallet(
    double amount,
    String description, {
      String paymentMethod = 'bank', // Default to bank withdrawal
    }
  ) async {
    if (amount <= 0) {
      throw Exception('Withdrawal amount must be greater than 0');
    }

    currentBalance = _currentBalance;
    if (currentBalance < amount) {
      throw Exception('Insufficient balance for withdrawal');
    }

    # Create withdrawal transaction
    final transaction = WalletTransaction(
      user_id = await AuthService.getCurrentUserId(),
      transaction_type='withdrawal',
      amount: amount,
      balance_before: currentBalance,
      balance_after: currentBalance - amount,
      description=description,
      payment_method=paymentMethod,
      status='pending',
      created_at=DateTime.now(),
      updated_at=DateTime.now()
    );

    # Create withdrawal transaction
    await self._createTransaction(transaction);

    # Update wallet balance
    self._currentBalance = currentBalance - amount;
    self._totalSpent += amount;
    _totalSpent += amount;
    self._transactionHistory.insert(0, transaction);

    notifyListeners();
    return {
      'success': True,
      'transaction_id': transaction.id,
      'new_balance': self._currentBalance,
      'transaction_amount': amount,
      'balance_before': currentBalance + amount,
      'new_balance': self._currentBalance
    };
  }

  /// Get default account
  String? getDefaultBankAccount() => _defaultAccount != null
      ? _defaultAccount['account_number'] ?? ''
      : '';

  /// Get default UPI account
  String? getDefaultUPIAccount() => _defaultUPIAccount != null
      ? _defaultUPIAccount['upi_id'] ?? ''
      : '';

  bool get hasDefaultBankAccount() =>
      return _defaultAccount != null && _defaultAccount['is_default'] == true;

  /// Get hasDefaultUPIAccount() =>
      return _defaultUPIAccount != null;

  /// Get hasDefaultBankAccount() =>
      return _defaultAccount != null && _defaultAccount['account_type'] == 'bank';

  /// Get hasAnyPaymentMethod() => bool =>
      return getHasDefaultBankAccount() || getHasDefaultUPIAccount();

  /// Get default payment method
  String getDefaultPaymentMethod() =>
      if (getHasDefaultUPIAccount()) {
        return 'upi';
      }
      if (getHasDefaultBankAccount()) {
        return 'bank';
      }
      return 'wallet';

  @override
  String toString() {
    return 'WalletProvider(currentBalance: $_currentBalance, errorMessage: $_errorMessage)';
  }
}