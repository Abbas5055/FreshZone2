import 'package:flutter/foundation.dart';
import '../shared/services/api_service.dart';
import '../shared/utils/logger.dart';

class AdminProvider extends ChangeNotifier {
  bool _isLoading = false;
  Map<String, dynamic>? _dashboardData;
  List<dynamic> _products = [];
  List<dynamic> _discounts = [];
  List<dynamic> _flashSales = [];
  List<dynamic> _stockAlerts = [];
  List<dynamic> _activityLogs = [];
  String? _errorMessage;

  // Getters
  bool get isLoading => _isLoading;
  Map<String, dynamic>? get dashboardData => _dashboardData;
  List<dynamic> get products => _products;
  List<dynamic> get discounts => _discounts;
  List<dynamic> get flashSales => _flashSales;
  List<dynamic> get stockAlerts => _stockAlerts;
  List<dynamic> get activityLogs => _activityLogs;
  String? get errorMessage => _errorMessage;

  // Set loading state
  void _setLoading(bool loading) {
    _isLoading = loading;
    notifyListeners();
  }

  // Set error message
  void _setError(String? error) {
    _errorMessage = error;
    notifyListeners();
  }

  // Clear error message
  void _clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  // Get admin dashboard data
  Future<bool> getDashboardData() async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/dashboard',
      );

      _dashboardData = response;
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting dashboard data: $e');
      _setError('Failed to load dashboard data');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Get products with admin info
  Future<bool> getAdminProducts({
    int page = 1,
    int perPage = 20,
    String? search,
    String? categoryId,
    bool? isActive,
    bool lowStock = false,
  }) async {
    try {
      _setLoading(true);
      _clearError();

      final queryParams = <String, dynamic>{
        'page': page,
        'per_page': perPage,
        if (lowStock) 'low_stock': true,
        if (search != null) 'search': search,
        if (categoryId != null) 'category_id': categoryId,
        if (isActive != null) 'is_active': isActive,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/products',
        queryParams: queryParams,
      );

      _products = response['products'] ?? [];
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting admin products: $e');
      _setError('Failed to load products');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Update product price
  Future<bool> updateProductPrice(String productId, double newPrice) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'PUT',
        '/api/admin/products/$productId/price',
        data: {
          'regular_price': newPrice,
        },
      );

      // Update local product list if it exists
      final index = _products.indexWhere((p) => p['id'] == productId);
      if (index != -1) {
        _products[index]['regular_price'] = newPrice;
        notifyListeners();
      }

      return true;
    } catch (e) {
      Logger.e('Error updating product price: $e');
      _setError('Failed to update product price');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Update product stock
  Future<bool> updateProductStock(
    String productId,
    int newStock, {
    String operation = 'adjustment',
    String? reason,
  }) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'PUT',
        '/api/admin/products/$productId/stock',
        data: {
          'stock_quantity': newStock,
          'operation': operation,
          if (reason != null) 'reason': reason,
        },
      );

      // Update local product list if it exists
      final index = _products.indexWhere((p) => p['id'] == productId);
      if (index != -1) {
        _products[index]['stock_quantity'] = newStock;
        notifyListeners();
      }

      return true;
    } catch (e) {
      Logger.e('Error updating product stock: $e');
      _setError('Failed to update product stock');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Bulk update products
  Future<bool> bulkUpdateProducts(List<Map<String, dynamic>> updates) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'PUT',
        '/api/admin/products/bulk-update',
        data: {
          'updates': updates,
        },
      );

      // Refresh products list
      await getAdminProducts();
      return true;
    } catch (e) {
      Logger.e('Error bulk updating products: $e');
      _setError('Failed to bulk update products');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Create discount
  Future<bool> createDiscount(Map<String, dynamic> discountData) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/admin/discounts',
        data: discountData,
      );

      // Refresh discounts list
      await getDiscounts();
      return true;
    } catch (e) {
      Logger.e('Error creating discount: $e');
      _setError('Failed to create discount');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Get discounts
  Future<bool> getDiscounts({bool? isActive}) async {
    try {
      _setLoading(true);
      _clearError();

      final queryParams = <String, dynamic>{
        if (isActive != null) 'is_active': isActive,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/discounts',
        queryParams: queryParams,
      );

      _discounts = response;
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting discounts: $e');
      _setError('Failed to load discounts');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Create flash sale
  Future<bool> createFlashSale(Map<String, dynamic> saleData) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'POST',
        '/api/admin/flash-sales',
        data: saleData,
      );

      // Refresh flash sales list
      await getFlashSales();
      return true;
    } catch (e) {
      Logger.e('Error creating flash sale: $e');
      _setError('Failed to create flash sale');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Get flash sales
  Future<bool> getFlashSales({bool? isActive}) async {
    try {
      _setLoading(true);
      _clearError();

      final queryParams = <String, dynamic>{
        if (isActive != null) 'is_active': isActive,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/flash-sales',
        queryParams: queryParams,
      );

      _flashSales = response;
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting flash sales: $e');
      _setError('Failed to load flash sales');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Get stock alerts
  Future<bool> getStockAlerts({bool isResolved = false}) async {
    try {
      _setLoading(true);
      _clearError();

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/stock-alerts',
        queryParams: {
          'is_resolved': isResolved,
        },
      );

      _stockAlerts = response;
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting stock alerts: $e');
      _setError('Failed to load stock alerts');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Resolve stock alert
  Future<bool> resolveStockAlert(String alertId) async {
    try {
      _clearError();

      await ApiService._makeAuthenticatedRequest(
        'PUT',
        '/api/admin/stock-alerts/$alertId/resolve',
      );

      // Remove from local list
      _stockAlerts.removeWhere((alert) => alert['id'] == alertId);
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error resolving stock alert: $e');
      _setError('Failed to resolve stock alert');
      return false;
    }
  }

  // Get activity logs
  Future<bool> getActivityLogs({
    int page = 1,
    int perPage = 20,
    String? entityType,
  }) async {
    try {
      _setLoading(true);
      _clearError();

      final queryParams = <String, dynamic>{
        'page': page,
        'per_page': perPage,
        if (entityType != null) 'entity_type': entityType,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/activity-logs',
        queryParams: queryParams,
      );

      _activityLogs = response;
      notifyListeners();
      return true;
    } catch (e) {
      Logger.e('Error getting activity logs: $e');
      _setError('Failed to load activity logs');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Get inventory report
  Future<Map<String, dynamic>?> getInventoryReport({int? lowStockThreshold}) async {
    try {
      _clearError();

      final queryParams = <String, dynamic>{
        if (lowStockThreshold != null) 'low_stock_threshold': lowStockThreshold,
      };

      final response = await ApiService._makeAuthenticatedRequest(
        'GET',
        '/api/admin/inventory-report',
        queryParams: queryParams,
      );

      return response;
    } catch (e) {
      Logger.e('Error getting inventory report: $e');
      _setError('Failed to load inventory report');
      return null;
    }
  }

  // Refresh all data
  Future<void> refreshAllData() async {
    await Future.wait([
      getDashboardData(),
      getAdminProducts(),
      getDiscounts(),
      getFlashSales(isActive: true),
      getStockAlerts(),
    ]);
  }
}