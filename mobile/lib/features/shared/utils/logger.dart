import 'package:logger/logger.dart';

class AppLogger {
  static final Logger _logger = Logger(
    printer: PrettyPrinter(
      methodCount: 2,
      errorMethodCount: 8,
      lineLength: 120,
      colors: true,
      printEmojis: true,
      printTime: true,
    ),
  );

  static void d(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.d(message, error: error, stackTrace: stackTrace);
  }

  static void i(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.i(message, error: error, stackTrace: stackTrace);
  }

  static void w(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.w(message, error: error, stackTrace: stackTrace);
  }

  static void e(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.e(message, error: error, stackTrace: stackTrace);
  }

  static void v(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.v(message, error: error, stackTrace: stackTrace);
  }

  static void wtf(String message, [Object? error, StackTrace? stackTrace]) {
    _logger.wtf(message, error: error, stackTrace: stackTrace);
  }
}

// Global logger instance
Logger get logger => AppLogger._logger;

// Shorthand methods
class Logger {
  static void d(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.d(message, error, stackTrace);
  }

  static void i(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.i(message, error, stackTrace);
  }

  static void w(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.w(message, error, stackTrace);
  }

  static void e(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.e(message, error, stackTrace);
  }

  static void v(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.v(message, error, stackTrace);
  }

  static void wtf(String message, [Object? error, StackTrace? stackTrace]) {
    AppLogger.wtf(message, error, stackTrace);
  }
}