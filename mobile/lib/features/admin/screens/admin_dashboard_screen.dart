import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../admin_provider.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/loading_widget.dart';

class AdminDashboardScreen extends StatefulWidget {
  const AdminDashboardScreen({super.key});

  @override
  State<AdminDashboardScreen> createState() => _AdminDashboardScreenState();
}

class _AdminDashboardScreenState extends State<AdminDashboardScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadDashboardData();
    });
  }

  Future<void> _loadDashboardData() async {
    final adminProvider = Provider.of<AdminProvider>(context, listen: false);
    await adminProvider.getDashboardData();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Admin Dashboard'),
        backgroundColor: AppTheme.primaryColor,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _loadDashboardData,
          ),
        ],
      ),
      body: Consumer<AdminProvider>(
        builder: (context, adminProvider, child) {
          if (adminProvider.isLoading) {
            return const LoadingWidget();
          }

          if (adminProvider.errorMessage != null) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.error_outline,
                    size: 64,
                    color: AppTheme.errorColor,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Error loading dashboard',
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    adminProvider.errorMessage!,
                    style: Theme.of(context).textTheme.bodyMedium,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: _loadDashboardData,
                    child: const Text('Retry'),
                  ),
                ],
              ),
            );
          }

          final dashboardData = adminProvider.dashboardData;
          if (dashboardData == null) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.dashboard_outlined,
                    size: 64,
                    color: AppTheme.textSecondary,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'No dashboard data available',
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: _loadDashboardData,
                    child: const Text('Load Dashboard'),
                  ),
                ],
              ),
            );
          }

          return RefreshIndicator(
            onRefresh: _loadDashboardData,
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Overview Cards
                  _buildOverviewCards(dashboardData),
                  const SizedBox(height: 24),

                  // Quick Actions
                  _buildQuickActions(context),
                  const SizedBox(height: 24),

                  // Stock Alerts
                  _buildStockAlertsSection(dashboardData),
                  const SizedBox(height: 24),

                  // Recent Activity
                  _buildRecentActivitySection(dashboardData),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildOverviewCards(Map<String, dynamic> dashboardData) {
    final products = dashboardData['products'] as Map<String, dynamic>? ?? {};
    final categories = dashboardData['categories'] as int? ?? 0;
    final promotions = dashboardData['promotions'] as Map<String, dynamic>? ?? {};
    final inventory = dashboardData['inventory'] as Map<String, dynamic>? ?? {};

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Overview',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 16),
        GridView.count(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisCount: 2,
          crossAxisSpacing: 16,
          mainAxisSpacing: 16,
          childAspectRatio: 1.5,
          children: [
            _buildStatCard(
              'Total Products',
              '${products['total'] ?? 0}',
              Icons.inventory_2_outlined,
              AppTheme.primaryColor,
            ),
            _buildStatCard(
              'Active Products',
              '${products['active'] ?? 0}',
              Icons.check_circle_outline,
              AppTheme.successColor,
            ),
            _buildStatCard(
              'Categories',
              '$categories',
              Icons.category_outlined,
              AppTheme.zoneBlue,
            ),
            _buildStatCard(
              'Active Discounts',
              '${promotions['active_discounts'] ?? 0}',
              Icons.local_offer_outlined,
              AppTheme.warningColor,
            ),
            _buildStatCard(
              'Flash Sales',
              '${promotions['active_flash_sales'] ?? 0}',
              Icons.flash_on_outlined,
              AppTheme.secondaryColor,
            ),
            _buildStatCard(
              'Stock Alerts',
              '${inventory['pending_alerts'] ?? 0}',
              Icons.warning_amber_outlined,
              AppTheme.errorColor,
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildStatCard(String title, String value, IconData icon, Color color) {
    return Card(
      elevation: 4,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: color, size: 24),
                const Spacer(),
                Text(
                  value,
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: color,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              title,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: AppTheme.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildQuickActions(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Quick Actions',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: _buildActionButton(
                'Manage Products',
                Icons.inventory,
                AppTheme.primaryColor,
                () => Navigator.pushNamed(context, '/admin/products'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildActionButton(
                'Create Discount',
                Icons.local_offer,
                AppTheme.secondaryColor,
                () => Navigator.pushNamed(context, '/admin/discounts'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: _buildActionButton(
                'Flash Sales',
                Icons.flash_on,
                AppTheme.warningColor,
                () => Navigator.pushNamed(context, '/admin/flash-sales'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildActionButton(
                'Inventory Report',
                Icons.assessment,
                AppTheme.zoneBlue,
                () => _showInventoryReport(),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildActionButton(
    String title,
    IconData icon,
    Color color,
    VoidCallback onTap,
  ) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          border: Border.all(color: color.withOpacity(0.3)),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          children: [
            Icon(icon, color: color, size: 32),
            const SizedBox(height: 8),
            Text(
              title,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                fontWeight: FontWeight.w500,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStockAlertsSection(Map<String, dynamic> dashboardData) {
    final inventory = dashboardData['inventory'] as Map<String, dynamic>? ?? {};
    final pendingAlerts = inventory['pending_alerts'] as int? ?? 0;

    if (pendingAlerts == 0) {
      return const SizedBox.shrink();
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Stock Alerts',
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
            TextButton(
              onPressed: () => Navigator.pushNamed(context, '/admin/stock-alerts'),
              child: const Text('View All'),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppTheme.errorColor.withOpacity(0.1),
            border: Border.all(color: AppTheme.errorColor.withOpacity(0.3)),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Row(
            children: [
              Icon(
                Icons.warning_amber,
                color: AppTheme.errorColor,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  'You have $pendingAlerts pending stock alert${pendingAlerts == 1 ? '' : 's'}. '
                  'Some products may be running low on stock.',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildRecentActivitySection(Map<String, dynamic> dashboardData) {
    final activities = dashboardData['recent_activities'] as List<dynamic>? ?? [];

    if (activities.isEmpty) {
      return const SizedBox.shrink();
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Recent Activity',
          style: Theme.of(context).textTheme.headlineSmall?.copyWith(
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: Column(
            children: activities.take(5).map((activity) {
              return ListTile(
                leading: Icon(
                  _getActivityIcon(activity['action']),
                  color: AppTheme.primaryColor,
                ),
                title: Text(
                  _formatActivityTitle(activity['action']),
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.w500,
                  ),
                ),
                subtitle: Text(
                  'by ${activity['admin_user']} • ${_formatDateTime(activity['created_at'])}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: AppTheme.textSecondary,
                  ),
                ),
              );
            }).toList(),
          ),
        ),
      ],
    );
  }

  IconData _getActivityIcon(String action) {
    switch (action) {
      case 'create_product':
        return Icons.add_box_outlined;
      case 'update_price':
        return Icons.price_change_outlined;
      case 'update_stock':
        return Icons.inventory_outlined;
      case 'create_discount':
        return Icons.local_offer_outlined;
      case 'create_flash_sale':
        return Icons.flash_on_outlined;
      default:
        return Icons.info_outline;
    }
  }

  String _formatActivityTitle(String action) {
    switch (action) {
      case 'create_product':
        return 'Product Created';
      case 'update_price':
        return 'Price Updated';
      case 'update_stock':
        return 'Stock Updated';
      case 'create_discount':
        return 'Discount Created';
      case 'create_flash_sale':
        return 'Flash Sale Created';
      case 'bulk_update':
        return 'Bulk Update';
      default:
        return action.replaceAll('_', ' ').split(' ').map((word) =>
          word[0].toUpperCase() + word.substring(1)
        ).join(' ');
    }
  }

  String _formatDateTime(String dateTimeString) {
    try {
      final dateTime = DateTime.parse(dateTimeString);
      final now = DateTime.now();
      final difference = now.difference(dateTime);

      if (difference.inMinutes < 1) {
        return 'Just now';
      } else if (difference.inMinutes < 60) {
        return '${difference.inMinutes}m ago';
      } else if (difference.inHours < 24) {
        return '${difference.inHours}h ago';
      } else {
        return '${difference.inDays}d ago';
      }
    } catch (e) {
      return dateTimeString;
    }
  }

  Future<void> _showInventoryReport() async {
    final adminProvider = Provider.of<AdminProvider>(context, listen: false);
    final report = await adminProvider.getInventoryReport();

    if (report != null && mounted) {
      showDialog(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Inventory Report'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Total Products: ${report['total_products']}'),
                const SizedBox(height: 8),
                Text('Low Stock Products: ${report['low_stock_products']}'),
                const SizedBox(height: 8),
                Text('Out of Stock Products: ${report['out_of_stock_products']}'),
                const SizedBox(height: 8),
                Text('Total Inventory Value: ₹${report['total_inventory_value'].toStringAsFixed(2)}'),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Close'),
            ),
          ],
        ),
      );
    }
  }
}