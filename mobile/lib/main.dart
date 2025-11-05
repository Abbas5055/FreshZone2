import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:provider/provider.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'features/auth/auth_provider.dart';
import 'features/cart/cart_provider.dart';
import 'features/navigation/app_router.dart';
import 'features/shared/theme/app_theme.dart';
import 'features/shared/services/api_service.dart';
import 'features/shared/services/storage_service.dart';
import 'features/shared/utils/logger.dart';
import 'firebase_options.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize Firebase
  try {
    await Firebase.initializeApp(
      options: DefaultFirebaseOptions.currentPlatform,
    );
    Logger.info('Firebase initialized successfully');
  } catch (e) {
    Logger.error('Failed to initialize Firebase: $e');
  }

  // Initialize services
  await StorageService.init();
  ApiService.init();

  runApp(const FreshZoneApp());
}

class FreshZoneApp extends StatelessWidget {
  const FreshZoneApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()),
        ChangeNotifierProvider(create: (_) => CartProvider()),
      ],
      child: MaterialApp.router(
        title: 'FreshZone',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        darkTheme: AppTheme.darkTheme,
        themeMode: ThemeMode.system,

        // Localization
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        supportedLocales: const [
          Locale('en', 'US'),
        ],

        // Router configuration
        routerConfig: AppRouter.router,

        // Builder for global error handling
        builder: (context, child) {
          return MediaQuery(
            data: MediaQuery.of(context).copyWith(
              textScaleFactor: 1.0, // Prevent text scaling issues
            ),
            child: child!,
          );
        },
      ),
    );
  }
}

// Global error handler
void handleGlobalError(FlutterErrorDetails details) {
  Logger.error('Global error: ${details.exception}');
  Logger.error('Stack trace: ${details.stack}');
}

// Set global error handler
void setupGlobalErrorHandler() {
  FlutterError.onError = handleGlobalError;
}