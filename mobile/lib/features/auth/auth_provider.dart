import 'package:flutter/foundation.dart';
import 'package:firebase_auth/firebase_auth.dart' as firebase_auth;
import '../shared/services/api_service.dart';
import '../shared/services/storage_service.dart';
import '../shared/utils/logger.dart';

class AuthProvider extends ChangeNotifier {
  final firebase_auth.FirebaseAuth _firebaseAuth = firebase_auth.FirebaseAuth.instance;

  // State variables
  bool _isLoading = false;
  bool _isAuthenticated = false;
  Map<String, dynamic>? _user;
  String? _errorMessage;

  // Getters
  bool get isLoading => _isLoading;
  bool get isAuthenticated => _isAuthenticated;
  Map<String, dynamic>? get user => _user;
  String? get errorMessage => _errorMessage;
  String? get displayName => _user?['full_name'];
  String? get email => _user?['email'];
  String? get profileImageUrl => _user?['profile_image_url'];

  AuthProvider() {
    _initializeAuth();
  }

  // Initialize authentication state
  Future<void> _initializeAuth() async {
    try {
      _setLoading(true);

      // Check for stored auth token
      final token = await StorageService.getAuthToken();
      if (token != null) {
        ApiService.setAuthToken(token);

        // Verify token with backend
        try {
          final userProfile = await ApiService.getCurrentUser();
          await _handleAuthSuccess(userProfile);
        } catch (e) {
          Logger.w('Stored token invalid, clearing it: $e');
          await _clearAuthData();
        }
      }

      // Listen to Firebase auth state changes
      _firebaseAuth.authStateChanges().listen((firebase_user) {
        if (firebase_user == null && _isAuthenticated) {
          // Firebase user logged out, clear local auth
          _clearAuthData();
        }
      });
    } catch (e) {
      Logger.e('Error initializing auth: $e');
      _setError('Failed to initialize authentication');
    } finally {
      _setLoading(false);
    }
  }

  // Phone number authentication
  Future<bool> signInWithPhoneNumber(String phoneNumber) async {
    try {
      _setLoading(true);
      _clearError();

      // For development/testing, skip OTP verification
      if (kDebugMode) {
        // Create a mock Firebase user for testing
        final mockCredential = firebase_auth.PhoneAuthProvider.credential(
          verificationId: 'mock_verification_id',
          smsCode: '123456',
        );

        final firebase_user = await _firebaseAuth.signInWithCredential(mockCredential);
        if (firebase_user.user != null) {
          return await _authenticateWithFirebase(firebase_user.user!);
        }
      } else {
        // Production flow - send OTP
        await _firebaseAuth.verifyPhoneNumber(
          phoneNumber: phoneNumber,
          verificationCompleted: (PhoneAuthCredential credential) async {
            // Auto-retrieval or instant verification
            final firebase_user = await _firebaseAuth.signInWithCredential(credential);
            if (firebase_user.user != null) {
              await _authenticateWithFirebase(firebase_user.user!);
            }
          },
          verificationFailed: (FirebaseAuthException e) {
            Logger.e('Phone verification failed: $e');
            _setError(_getFirebaseErrorMessage(e));
            _setLoading(false);
          },
          codeSent: (String verificationId, int? resendToken) {
            // OTP sent, you'll need to implement OTP input screen
            Logger.i('OTP sent to $phoneNumber');
            // Navigate to OTP verification screen
            // You'll need to implement this navigation
          },
          codeAutoRetrievalTimeout: (String verificationId) {
            // Auto-retrieval timeout
            Logger.w('Auto-retrieval timeout for $phoneNumber');
          },
        );
      }

      return false;
    } catch (e) {
      Logger.e('Error signing in with phone number: $e');
      _setError('Failed to sign in with phone number');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Verify OTP and complete sign in
  Future<bool> verifyOTP(String verificationId, String smsCode) async {
    try {
      _setLoading(true);
      _clearError();

      final credential = firebase_auth.PhoneAuthProvider.credential(
        verificationId: verificationId,
        smsCode: smsCode,
      );

      final firebase_user = await _firebaseAuth.signInWithCredential(credential);
      if (firebase_user.user != null) {
        return await _authenticateWithFirebase(firebase_user.user!);
      }

      return false;
    } catch (e) {
      Logger.e('Error verifying OTP: $e');
      _setError('Invalid verification code');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Email authentication
  Future<bool> signInWithEmail(String email, String password) async {
    try {
      _setLoading(true);
      _clearError();

      final firebase_user = await _firebaseAuth.signInWithEmailAndPassword(
        email: email,
        password: password,
      );

      if (firebase_user.user != null) {
        return await _authenticateWithFirebase(firebase_user.user!);
      }

      return false;
    } on firebase_auth.FirebaseAuthException catch (e) {
      Logger.e('Error signing in with email: $e');
      _setError(_getFirebaseErrorMessage(e));
      return false;
    } catch (e) {
      Logger.e('Unexpected error signing in with email: $e');
      _setError('Failed to sign in with email');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Email registration
  Future<bool> signUpWithEmail(String email, String password, String fullName) async {
    try {
      _setLoading(true);
      _clearError();

      final firebase_user = await _firebaseAuth.createUserWithEmailAndPassword(
        email: email,
        password: password,
      );

      if (firebase_user.user != null) {
        // Update display name
        await firebase_user.user!.updateDisplayName(fullName);

        return await _authenticateWithFirebase(firebase_user.user!);
      }

      return false;
    } on firebase_auth.FirebaseAuthException catch (e) {
      Logger.e('Error signing up with email: $e');
      _setError(_getFirebaseErrorMessage(e));
      return false;
    } catch (e) {
      Logger.e('Unexpected error signing up with email: $e');
      _setError('Failed to create account');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Google Sign-In
  Future<bool> signInWithGoogle() async {
    try {
      _setLoading(true);
      _clearError();

      // TODO: Implement Google Sign-In
      // You'll need to add google_sign_in package and configure it
      Logger.i('Google Sign-In not implemented yet');
      _setError('Google Sign-In not available');
      return false;
    } catch (e) {
      Logger.e('Error signing in with Google: $e');
      _setError('Failed to sign in with Google');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Authenticate with Firebase token
  Future<bool> _authenticateWithFirebase(firebase_auth.User firebaseUser) async {
    try {
      // Get ID token from Firebase
      final idToken = await firebaseUser.getIdToken();

      // Send token to backend
      final authResponse = await ApiService.firebaseAuth(idToken);

      // Handle successful authentication
      await _handleAuthSuccess(authResponse);

      return true;
    } catch (e) {
      Logger.e('Error authenticating with Firebase token: $e');
      _setError('Authentication failed');
      return false;
    }
  }

  // Handle successful authentication
  Future<void> _handleAuthSuccess(Map<String, dynamic> authResponse) async {
    final token = authResponse['access_token'];
    final userData = authResponse['user'];

    // Store auth data
    await StorageService.setAuthToken(token);
    await StorageService.setUserProfile(userData);

    // Update API service
    ApiService.setAuthToken(token);

    // Update state
    _user = userData;
    _isAuthenticated = true;
    _clearError();

    Logger.i('User authenticated successfully: ${userData['email']}');
    notifyListeners();
  }

  // Sign out
  Future<void> signOut() async {
    try {
      _setLoading(true);

      // Sign out from Firebase
      await _firebaseAuth.signOut();

      // Sign out from backend
      await ApiService.logout();

      // Clear local data
      await _clearAuthData();

      Logger.i('User signed out successfully');
    } catch (e) {
      Logger.e('Error signing out: $e');
      _setError('Failed to sign out');
    } finally {
      _setLoading(false);
    }
  }

  // Update user profile
  Future<bool> updateProfile(Map<String, dynamic> profileData) async {
    try {
      _setLoading(true);
      _clearError();

      final updatedProfile = await ApiService.updateUserProfile(profileData);

      // Update local storage
      await StorageService.setUserProfile(updatedProfile);

      // Update state
      _user = updatedProfile;
      notifyListeners();

      Logger.i('Profile updated successfully');
      return true;
    } catch (e) {
      Logger.e('Error updating profile: $e');
      _setError('Failed to update profile');
      return false;
    } finally {
      _setLoading(false);
    }
  }

  // Clear authentication data
  Future<void> _clearAuthData() async {
    await StorageService.clearAuthToken();
    await StorageService.clearUserProfile();
    ApiService.clearAuthToken();

    _user = null;
    _isAuthenticated = false;
    _clearError();

    notifyListeners();
  }

  // Helper methods
  void _setLoading(bool loading) {
    _isLoading = loading;
    notifyListeners();
  }

  void _setError(String error) {
    _errorMessage = error;
    notifyListeners();
  }

  void _clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  // Get user-friendly error messages
  String _getFirebaseErrorMessage(firebase_auth.FirebaseAuthException e) {
    switch (e.code) {
      case 'user-not-found':
        return 'No account found with this email address.';
      case 'wrong-password':
        return 'Incorrect password. Please try again.';
      case 'email-already-in-use':
        return 'An account with this email already exists.';
      case 'weak-password':
        return 'Password is too weak. Please choose a stronger password.';
      case 'invalid-email':
        return 'Invalid email address.';
      case 'user-disabled':
        return 'This account has been disabled.';
      case 'too-many-requests':
        return 'Too many failed attempts. Please try again later.';
      case 'operation-not-allowed':
        return 'This operation is not allowed.';
      case 'invalid-verification-code':
        return 'Invalid verification code.';
      case 'session-expired':
        return 'Verification code has expired. Please request a new one.';
      default:
        return 'An error occurred. Please try again.';
    }
  }

  // Check if user has specific role or permission
  bool hasPermission(String permission) {
    // TODO: Implement role-based permissions
    return _isAuthenticated;
  }

  // Refresh user data
  Future<void> refreshUser() async {
    if (!_isAuthenticated) return;

    try {
      final userProfile = await ApiService.getCurrentUser();
      await StorageService.setUserProfile(userProfile);
      _user = userProfile;
      notifyListeners();
    } catch (e) {
      Logger.e('Error refreshing user data: $e');
    }
  }
}