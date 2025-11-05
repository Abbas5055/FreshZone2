import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../auth/auth_screens.dart';
import '../fresh/fresh_screens.dart';
import '../zone/zone_screens.dart';
import '../auth/auth_provider.dart';
import '../shared/widgets/bottom_navigation.dart';

class AppRouter {
  static final GoRouter router = GoRouter(
    initialLocation: '/splash',
    redirect: (context, state) {
      final authProvider = Provider.of<AuthProvider>(context, listen: false);
      final isAuthenticated = authProvider.isAuthenticated;
      final isAuthRoute = state.location.startsWith('/auth');
      final isSplashRoute = state.location == '/splash';

      // Don't redirect from splash screen
      if (isSplashRoute) return null;

      // If not authenticated and not on auth route, redirect to login
      if (!isAuthenticated && !isAuthRoute) {
        return '/auth/login';
      }

      // If authenticated and on auth route, redirect to home
      if (isAuthenticated && isAuthRoute) {
        return '/fresh/home';
      }

      return null;
    },
    routes: [
      // Splash Screen
      GoRoute(
        path: '/splash',
        builder: (context, state) => const SplashScreen(),
      ),

      // Authentication Routes
      GoRoute(
        path: '/auth',
        builder: (context, state) => const AuthWrapperScreen(),
        routes: [
          GoRoute(
            path: '/login',
            builder: (context, state) => const LoginScreen(),
          ),
          GoRoute(
            path: '/register',
            builder: (context, state) => const RegisterScreen(),
          ),
          GoRoute(
            path: '/otp',
            builder: (context, state) {
              final phoneNumber = state.extra as String? ?? '';
              return OTPVerificationScreen(phoneNumber: phoneNumber);
            },
          ),
          GoRoute(
            path: '/forgot-password',
            builder: (context, state) => const ForgotPasswordScreen(),
          ),
        ],
      ),

      // Main App Routes with Bottom Navigation
      ShellRoute(
        builder: (context, state, child) {
          return MainNavigationScreen(child: child);
        },
        routes: [
          // Fresh Module Routes
          GoRoute(
            path: '/fresh',
            builder: (context, state) => const FreshHomeScreen(),
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const FreshHomeScreen(),
              ),
              GoRoute(
                path: '/search',
                builder: (context, state) => const SearchScreen(),
              ),
              GoRoute(
                path: '/categories',
                builder: (context, state) => const CategoriesScreen(),
              ),
              GoRoute(
                path: '/category/:slug',
                builder: (context, state) {
                  final slug = state.pathParameters['slug']!;
                  return CategoryScreen(slug: slug);
                },
              ),
              GoRoute(
                path: '/product/:id',
                builder: (context, state) {
                  final productId = state.pathParameters['id']!;
                  return ProductScreen(productId: productId);
                },
              ),
              GoRoute(
                path: '/cart',
                builder: (context, state) => const CartScreen(),
              ),
              GoRoute(
                path: '/checkout',
                builder: (context, state) => const CheckoutScreen(),
              ),
              GoRoute(
                path: '/orders',
                builder: (context, state) => const OrdersScreen(),
              ),
              GoRoute(
                path: '/order/:id',
                builder: (context, state) {
                  final orderId = state.pathParameters['id']!;
                  return OrderDetailScreen(orderId: orderId);
                },
              ),
              GoRoute(
                path: '/profile',
                builder: (context, state) => const ProfileScreen(),
              ),
              GoRoute(
                path: '/addresses',
                builder: (context, state) => const AddressesScreen(),
              ),
              GoRoute(
                path: '/address/add',
                builder: (context, state) => const AddAddressScreen(),
              ),
              GoRoute(
                path: '/address/edit/:id',
                builder: (context, state) {
                  final addressId = state.pathParameters['id']!;
                  return EditAddressScreen(addressId: addressId);
                },
              ),
            ],
          ),

          // Orders Tab
          GoRoute(
            path: '/orders',
            builder: (context, state) => const OrdersScreen(),
          ),

          // Cart Tab
          GoRoute(
            path: '/cart',
            builder: (context, state) => const CartScreen(),
          ),

          // Zone Module Routes
          GoRoute(
            path: '/zone',
            builder: (context, state) => const ZoneHomeScreen(),
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const ZoneHomeScreen(),
              ),
              GoRoute(
                path: '/roadmap',
                builder: (context, state) => const RoadmapScreen(),
              ),
              GoRoute(
                path: '/feature/:id',
                builder: (context, state) {
                  final featureId = state.pathParameters['id']!;
                  return FeatureDetailScreen(featureId: featureId);
                },
              ),
              GoRoute(
                path: '/feedback',
                builder: (context, state) => const FeedbackScreen(),
              ),
              GoRoute(
                path: '/beta',
                builder: (context, state) => const BetaFeaturesScreen(),
              ),
              GoRoute(
                path: '/beta/:id',
                builder: (context, state) {
                  final betaId = state.pathParameters['id']!;
                  return BetaFeatureScreen(betaId: betaId);
                },
              ),
              GoRoute(
                path: '/community',
                builder: (context, state) => const CommunityScreen(),
              ),
              GoRoute(
                path: '/campaigns',
                builder: (context, state) => const CampaignsScreen(),
              ),
              GoRoute(
                path: '/campaign/:id',
                builder: (context, state) {
                  final campaignId = state.pathParameters['id']!;
                  return CampaignDetailScreen(campaignId: campaignId);
                },
              ),
            ],
          ),
        ],
      ),

      // Settings Modal Route
      GoRoute(
        path: '/settings',
        builder: (context, state) => const SettingsScreen(),
      ),

      // Support Modal Route
      GoRoute(
        path: '/support',
        builder: (context, state) => const SupportScreen(),
      ),

      // About Modal Route
      GoRoute(
        path: '/about',
        builder: (context, state) => const AboutScreen(),
      ),
    ],
    errorBuilder: (context, state) => ErrorScreen(error: state.error.toString()),
  );
}

// Error Screen
class ErrorScreen extends StatelessWidget {
  final String error;

  const ErrorScreen({super.key, required this.error});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Error')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(
                Icons.error_outline,
                size: 64,
                color: Colors.red,
              ),
              const SizedBox(height: 16),
              const Text(
                'An error occurred',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              Text(
                error,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.grey),
              ),
              const SizedBox(height: 24),
              ElevatedButton(
                onPressed: () => context.go('/'),
                child: const Text('Go Home'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}