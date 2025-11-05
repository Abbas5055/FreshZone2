import 'dart:convert';
import 'dart:io';
import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:logger/logger.dart';

import '../utils/logger.dart';
import '../storage/storage_service.dart';

class ApiService {
  static late Dio _dio;
  static const String _baseUrl = 'http://localhost:8000';

  static void init() {
    _dio = Dio(BaseOptions(
      baseUrl: _baseUrl,
      connectTimeout: const Duration(seconds: 30),
      receiveTimeout: const Duration(seconds: 30),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    ));

    // Add interceptors
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          // Add auth token if available
          final token = await StorageService.getAuthToken();
          if (token != null) {
            options.headers['Authorization'] = 'Bearer $token';
          }

          Logger.d('API Request: ${options.method} ${options.uri}');
          if (options.data != null) {
            Logger.d('Request data: ${options.data}');
          }

          handler.next(options);
        },
        onResponse: (response, handler) {
          Logger.d('API Response: ${response.statusCode} ${response.requestOptions.uri}');
          if (kDebugMode) {
            Logger.d('Response data: ${response.data}');
          }
          handler.next(response);
        },
        onError: (error, handler) {
          Logger.e('API Error: ${error.message}');
          Logger.e('Response data: ${error.response?.data}');

          // Handle common errors
          if (error.response?.statusCode == 401) {
            // Token expired, clear it and notify auth provider
            StorageService.clearAuthToken();
            // You can broadcast an event here to notify auth provider
          }

          handler.next(error);
        },
      ),
    );

    // Add logging interceptor for debug mode
    if (kDebugMode) {
      _dio.interceptors.add(LogInterceptor(
        requestBody: true,
        responseBody: true,
        logPrint: (obj) => Logger.d(obj.toString()),
      ));
    }
  }

  static Dio get dio => _dio;

  // Auth endpoints
  static Future<Map<String, dynamic>> firebaseAuth(String idToken) async {
    try {
      final response = await _dio.post('/api/auth/firebase', data: {
        'id_token': idToken,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> getCurrentUser() async {
    try {
      final response = await _dio.get('/api/auth/me');
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> updateUserProfile(Map<String, dynamic> data) async {
    try {
      final response = await _dio.put('/api/auth/profile', data: data);
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<void> logout() async {
    try {
      await _dio.post('/api/auth/logout');
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  // Product endpoints
  static Future<Map<String, dynamic>> getProducts({
    String? categoryId,
    String? search,
    String? brand,
    double? minPrice,
    double? maxPrice,
    bool? isFeatured,
    int page = 1,
    int perPage = 20,
    String sortBy = 'created_at',
    String sortOrder = 'desc',
  }) async {
    try {
      final queryParams = <String, dynamic>{
        'page': page,
        'per_page': perPage,
        'sort_by': sortBy,
        'sort_order': sortOrder,
      };

      if (categoryId != null) queryParams['category_id'] = categoryId;
      if (search != null) queryParams['search'] = search;
      if (brand != null) queryParams['brand'] = brand;
      if (minPrice != null) queryParams['min_price'] = minPrice;
      if (maxPrice != null) queryParams['max_price'] = maxPrice;
      if (isFeatured != null) queryParams['is_featured'] = isFeatured;

      final response = await _dio.get('/api/products', queryParameters: queryParams);
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<List<dynamic>> getCategories({bool activeOnly = true}) async {
    try {
      final response = await _dio.get('/api/categories', queryParameters: {
        'active_only': activeOnly,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> getProductById(String productId) async {
    try {
      final response = await _dio.get('/api/products/$productId');
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<List<dynamic>> getFeaturedProducts({int limit = 10}) async {
    try {
      final response = await _dio.get('/api/products/featured', queryParameters: {
        'limit': limit,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<List<dynamic>> searchProducts(String query, {int limit = 20}) async {
    try {
      final response = await _dio.get('/api/products/search', queryParameters: {
        'q': query,
        'limit': limit,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  // Cart endpoints
  static Future<Map<String, dynamic>> getCart() async {
    try {
      final response = await _dio.get('/api/cart');
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> addToCart(String productId, int quantity) async {
    try {
      final response = await _dio.post('/api/cart', data: {
        'product_id': productId,
        'quantity': quantity,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> updateCartItem(String productId, int quantity) async {
    try {
      final response = await _dio.put('/api/cart/$productId', queryParameters: {
        'quantity': quantity,
      });
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> removeFromCart(String productId) async {
    try {
      final response = await _dio.delete('/api/cart/$productId');
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Future<Map<String, dynamic>> clearCart() async {
    try {
      final response = await _dio.delete('/api/cart');
      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }

  static Exception _handleDioError(DioException error) {
    switch (error.type) {
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.receiveTimeout:
        return Exception('Connection timeout. Please check your internet connection.');

      case DioExceptionType.badResponse:
        final statusCode = error.response?.statusCode;
        final message = error.response?.data?['error'] ?? 'Something went wrong';

        switch (statusCode) {
          case 400:
            return Exception('Bad request: $message');
          case 401:
            return Exception('Unauthorized: Please login again.');
          case 403:
            return Exception('Forbidden: $message');
          case 404:
            return Exception('Not found: $message');
          case 422:
            return Exception('Validation error: $message');
          case 500:
            return Exception('Server error. Please try again later.');
          default:
            return Exception('Error: $message');
        }

      case DioExceptionType.cancel:
        return Exception('Request cancelled.');

      case DioExceptionType.unknown:
        if (error.error is SocketException) {
          return Exception('No internet connection. Please check your network.');
        }
        return Exception('Unknown error occurred. Please try again.');

      default:
        return Exception('An error occurred. Please try again.');
    }
  }

  static void setAuthToken(String token) {
    _dio.options.headers['Authorization'] = 'Bearer $token';
  }

  static void clearAuthToken() {
    _dio.options.headers.remove('Authorization');
  }

  // Helper method for authenticated requests
  static Future<Map<String, dynamic>> _makeAuthenticatedRequest(
    String method,
    String path, {
    Map<String, dynamic>? data,
    Map<String, dynamic>? queryParams,
  }) async {
    try {
      Options options = Options();

      if (data != null) {
        options.data = data;
      }

      if (queryParams != null) {
        options.queryParameters = queryParams;
      }

      Response response;
      switch (method.toUpperCase()) {
        case 'GET':
          response = await _dio.get(path, options: options);
          break;
        case 'POST':
          response = await _dio.post(path, options: options);
          break;
        case 'PUT':
          response = await _dio.put(path, options: options);
          break;
        case 'DELETE':
          response = await _dio.delete(path, options: options);
          break;
        default:
          throw Exception('Unsupported HTTP method: $method');
      }

      return response.data;
    } on DioException catch (e) {
      throw _handleDioError(e);
    }
  }
}