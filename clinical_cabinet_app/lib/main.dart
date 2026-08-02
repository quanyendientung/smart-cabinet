import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/presentation/login_screen.dart';
import 'features/auth/presentation/providers.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    const ProviderScope(
      child: ClinicalCabinetApp(),
    ),
  );
}

class ClinicalCabinetApp extends ConsumerStatefulWidget {
  const ClinicalCabinetApp({super.key});

  @override
  ConsumerState<ClinicalCabinetApp> createState() => _ClinicalCabinetAppState();
}

class _ClinicalCabinetAppState extends ConsumerState<ClinicalCabinetApp> {
  late final GoRouter _router;

  @override
  void initState() {
    super.initState();
    _router = _createRouter();
    // Check auth status on app start
    Future.microtask(() {
      ref.read(authNotifierProvider.notifier).checkAuthStatus();
    });
  }

  GoRouter _createRouter() {
    return GoRouter(
      initialLocation: '/login',
      redirect: (context, state) {
        final authState = ref.read(authNotifierProvider);
        final isAuthenticated = authState is AuthAuthenticated;
        final isOnLogin = state.matchedLocation == '/login';

        // If authenticated and on login, redirect to home
        if (isAuthenticated && isOnLogin) {
          return '/home';
        }

        // If not authenticated and not on login, redirect to login
        if (!isAuthenticated && !isOnLogin) {
          return '/login';
        }

        return null;
      },
      refreshListenable: _AuthNotifierListener(ref),
      routes: [
        GoRoute(
          path: '/login',
          name: 'login',
          builder: (context, state) => const LoginScreen(),
        ),
        GoRoute(
          path: '/home',
          name: 'home',
          builder: (context, state) => const _HomeScreen(),
        ),
        GoRoute(
          path: '/inventory',
          name: 'inventory',
          builder: (context, state) => const _InventoryScreen(),
        ),
        GoRoute(
          path: '/dispense',
          name: 'dispense',
          builder: (context, state) => const _DispenseScreen(),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'Smart Cabinet - Clinical Interface',
      theme: AppTheme.lightTheme,
      routerConfig: _router,
      debugShowCheckedModeBanner: false,
    );
  }
}

/// Listenable that triggers router refresh on auth state changes.
class _AuthNotifierListener extends ChangeNotifier {
  _AuthNotifierListener(this._ref) {
    _ref.listen(authNotifierProvider, (_, __) {
      notifyListeners();
    });
  }
  final Ref _ref;
}

/// Home screen (placeholder).
class _HomeScreen extends ConsumerWidget {
  const _HomeScreen();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final nurse = ref.watch(currentNurseProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Smart Cabinet'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () {
              ref.read(authNotifierProvider.notifier).logout();
            },
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Welcome, ${nurse?.fullName ?? 'User'}',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: 8),
            Text(
              '${nurse?.department ?? ''} Department',
              style: Theme.of(context).textTheme.bodyLarge,
            ),
            const SizedBox(height: 32),
            Expanded(
              child: GridView.count(
                crossAxisCount: 2,
                mainAxisSpacing: 16,
                crossAxisSpacing: 16,
                children: [
                  _DashboardCard(
                    title: 'Inventory',
                    subtitle: 'View & manage stock',
                    icon: Icons.inventory_2_outlined,
                    color: Colors.blue,
                    onTap: () => context.goNamed('inventory'),
                  ),
                  _DashboardCard(
                    title: 'Dispense',
                    subtitle: 'Issue medications',
                    icon: Icons.medication_outlined,
                    color: Colors.green,
                    onTap: () => context.goNamed('dispense'),
                  ),
                  _DashboardCard(
                    title: 'Reports',
                    subtitle: 'View activity logs',
                    icon: Icons.assessment_outlined,
                    color: Colors.orange,
                    onTap: () {},
                  ),
                  _DashboardCard(
                    title: 'Settings',
                    subtitle: 'App preferences',
                    icon: Icons.settings_outlined,
                    color: Colors.grey,
                    onTap: () {},
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Dashboard card widget.
class _DashboardCard extends StatelessWidget {
  final String title;
  final String subtitle;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  const _DashboardCard({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 48, color: color),
              const SizedBox(height: 12),
              Text(
                title,
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                subtitle,
                style: Theme.of(context).textTheme.bodySmall,
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Inventory screen (placeholder).
class _InventoryScreen extends StatelessWidget {
  const _InventoryScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Inventory'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.goNamed('home'),
        ),
      ),
      body: const Center(
        child: Text('Inventory Management - Coming Soon'),
      ),
    );
  }
}

/// Dispense screen (placeholder).
class _DispenseScreen extends StatelessWidget {
  const _DispenseScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Dispense'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => context.goNamed('home'),
        ),
      ),
      body: const Center(
        child: Text('Medication Dispensing - Coming Soon'),
      ),
    );
  }
}
