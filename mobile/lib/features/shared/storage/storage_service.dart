import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:convert';

class StorageService {
  static const FlutterSecureStorage _secureStorage = FlutterSecureStorage();
  static SharedPreferences? _prefs;

  static const String _authTokenKey = 'auth_token';
  static const String _userProfileKey = 'user_profile';
  static const String _cartKey = 'shopping_cart';
  static const String _favoritesKey = 'favorites';
  static const String _addressKey = 'user_addresses';
  static const String _firstLaunchKey = 'first_launch';

  static Future<void> init() async {
    _prefs = await SharedPreferences.getInstance();
  }

  // Auth token operations
  static Future<void> setAuthToken(String token) async {
    await _secureStorage.write(key: _authTokenKey, value: token);
  }

  static Future<String?> getAuthToken() async {
    return await _secureStorage.read(key: _authTokenKey);
  }

  static Future<void> clearAuthToken() async {
    await _secureStorage.delete(key: _authTokenKey);
  }

  // User profile operations
  static Future<void> setUserProfile(Map<String, dynamic> profile) async {
    await _secureStorage.write(
      key: _userProfileKey,
      value: jsonEncode(profile),
    );
  }

  static Future<Map<String, dynamic>?> getUserProfile() async {
    final profileJson = await _secureStorage.read(key: _userProfileKey);
    if (profileJson != null) {
      return jsonDecode(profileJson) as Map<String, dynamic>;
    }
    return null;
  }

  static Future<void> clearUserProfile() async {
    await _secureStorage.delete(key: _userProfileKey);
  }

  // Shopping cart operations
  static Future<void> setCart(List<Map<String, dynamic>> cartItems) async {
    await _prefs?.setString(_cartKey, jsonEncode(cartItems));
  }

  static Future<List<Map<String, dynamic>>> getCart() async {
    final cartJson = _prefs?.getString(_cartKey);
    if (cartJson != null) {
      final List<dynamic> decoded = jsonDecode(cartJson);
      return decoded.cast<Map<String, dynamic>>();
    }
    return [];
  }

  static Future<void> clearCart() async {
    await _prefs?.remove(_cartKey);
  }

  // Favorites operations
  static Future<void> setFavorites(List<String> productIds) async {
    await _prefs?.setStringList(_favoritesKey, productIds);
  }

  static Future<List<String>> getFavorites() async {
    return _prefs?.getStringList(_favoritesKey) ?? [];
  }

  static Future<void> addToFavorites(String productId) async {
    final favorites = await getFavorites();
    if (!favorites.contains(productId)) {
      favorites.add(productId);
      await setFavorites(favorites);
    }
  }

  static Future<void> removeFromFavorites(String productId) async {
    final favorites = await getFavorites();
    favorites.remove(productId);
    await setFavorites(favorites);
  }

  static Future<bool> isFavorite(String productId) async {
    final favorites = await getFavorites();
    return favorites.contains(productId);
  }

  // Address operations
  static Future<void> setAddresses(List<Map<String, dynamic>> addresses) async {
    await _secureStorage.write(
      key: _addressKey,
      value: jsonEncode(addresses),
    );
  }

  static Future<List<Map<String, dynamic>>> getAddresses() async {
    final addressesJson = await _secureStorage.read(key: _addressKey);
    if (addressesJson != null) {
      final List<dynamic> decoded = jsonDecode(addressesJson);
      return decoded.cast<Map<String, dynamic>>();
    }
    return [];
  }

  static Future<void> addAddress(Map<String, dynamic> address) async {
    final addresses = await getAddresses();
    addresses.add(address);
    await setAddresses(addresses);
  }

  static Future<void> updateAddress(String addressId, Map<String, dynamic> updatedAddress) async {
    final addresses = await getAddresses();
    final index = addresses.indexWhere((addr) => addr['id'] == addressId);
    if (index != -1) {
      addresses[index] = updatedAddress;
      await setAddresses(addresses);
    }
  }

  static Future<void> removeAddress(String addressId) async {
    final addresses = await getAddresses();
    addresses.removeWhere((addr) => addr['id'] == addressId);
    await setAddresses(addresses);
  }

  // App preferences
  static Future<void> setFirstLaunch(bool isFirstLaunch) async {
    await _prefs?.setBool(_firstLaunchKey, isFirstLaunch);
  }

  static Future<bool> isFirstLaunch() async {
    return _prefs?.getBool(_firstLaunchKey) ?? true;
  }

  // Generic storage operations
  static Future<void> setString(String key, String value) async {
    await _prefs?.setString(key, value);
  }

  static Future<String?> getString(String key, [String? defaultValue]) async {
    return _prefs?.getString(key) ?? defaultValue;
  }

  static Future<void> setBool(String key, bool value) async {
    await _prefs?.setBool(key, value);
  }

  static Future<bool> getBool(String key, [bool defaultValue = false]) async {
    return _prefs?.getBool(key) ?? defaultValue;
  }

  static Future<void> setInt(String key, int value) async {
    await _prefs?.setInt(key, value);
  }

  static Future<int> getInt(String key, [int defaultValue = 0]) async {
    return _prefs?.getInt(key) ?? defaultValue;
  }

  static Future<void> setDouble(String key, double value) async {
    await _prefs?.setDouble(key, value);
  }

  static Future<double> getDouble(String key, [double defaultValue = 0.0]) async {
    return _prefs?.getDouble(key) ?? defaultValue;
  }

  static Future<void> remove(String key) async {
    await _prefs?.remove(key);
  }

  static Future<void> clear() async {
    await _prefs?.clear();
    await _secureStorage.deleteAll();
  }
}