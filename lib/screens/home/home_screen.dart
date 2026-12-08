import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/product_provider.dart';
import '../../widgets/app_drawer.dart';
import '../../widgets/optimized_image.dart';
import '../../models/product_model.dart';
import '../products/product_detail_screen.dart';
import '../orders/orders_screen.dart';
import '../profile/profile_screen.dart';
import '../profile/balance_history_screen.dart';
import '../payment/send_money_screen.dart';
import '../pages/about_screen.dart';
import '../pages/terms_screen.dart';
import '../notifications/notifications_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _selectedIndex = 0;

  final List<Widget> _screens = [
    const ProductsHomeScreen(), // 0: المنتجات
    const SizedBox.shrink(), // 1: محجوز
    const OrdersScreen(), // 2: طلباتي
    const BalanceHistoryScreen(), // 3: رصيدي
    const SendMoneyScreen(), // 4: إرسال دفعة
    const SizedBox.shrink(), // 5
    const AboutScreen(), // 6
    const TermsScreen(), // 7
    const ProfileScreen(), // 8
    const NotificationsScreen(), // 9
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<ProductProvider>(context, listen: false).loadProducts();
    });
  }

  @override
  Widget build(BuildContext context) {
    int bottomNavIndex = 0;
    if (_selectedIndex == 0) {
      bottomNavIndex = 0;
    } else if (_selectedIndex == 2) {
      bottomNavIndex = 1;
    } else if (_selectedIndex == 4) {
      bottomNavIndex = 2;
    }

    return Scaffold(
      endDrawer: AppDrawer(
        selectedIndex: _selectedIndex,
        onItemSelected: (index) {
          setState(() {
            _selectedIndex = index;
          });
        },
      ),
      body: _screens[_selectedIndex],
      bottomNavigationBar: Builder(
        builder: (context) => Container(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Color(0xFF7C3AED),
                Color(0xFF8B5CF6),
                Color(0xFFA78BFA),
              ],
            ),
          ),
          child: BottomNavigationBar(
            currentIndex: bottomNavIndex,
            onTap: (index) {
              if (index == 0) {
                setState(() => _selectedIndex = 0);
              } else if (index == 1) {
                setState(() => _selectedIndex = 2);
              } else if (index == 2) {
                setState(() => _selectedIndex = 4);
              } else if (index == 3) {
                Scaffold.of(context).openEndDrawer();
              }
            },
            type: BottomNavigationBarType.fixed,
            backgroundColor: Colors.transparent,
            elevation: 0,
            selectedItemColor: Colors.white,
            unselectedItemColor: Colors.white70,
            selectedLabelStyle: const TextStyle(
              fontWeight: FontWeight.bold,
              fontSize: 12,
            ),
            unselectedLabelStyle: const TextStyle(fontSize: 11),
            items: const [
              BottomNavigationBarItem(
                icon: Icon(Icons.sports_esports_rounded),
                activeIcon: Icon(Icons.sports_esports_rounded),
                label: 'المنتجات',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.receipt_long_rounded),
                activeIcon: Icon(Icons.receipt_long_rounded),
                label: 'طلباتي',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.send_rounded),
                activeIcon: Icon(Icons.send_rounded),
                label: 'إرسال دفعة',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.menu_rounded),
                activeIcon: Icon(Icons.menu_rounded),
                label: 'القائمة',
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// أولاً المنتجات (منتجان بالصف)، ثم الباقات داخل صفحة المنتج
class ProductsHomeScreen extends StatelessWidget {
  const ProductsHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Consumer<ProductProvider>(
      builder: (context, productProvider, _) {
        return Scaffold(
          endDrawer: const AppDrawer(),
          appBar: AppBar(
            leading: const SizedBox.shrink(),
            actions: [
              IconButton(
                icon: const Icon(Icons.menu),
                onPressed: () => Scaffold.of(context).openEndDrawer(),
              ),
            ],
            title: const Text('المنتجات'),
          ),
          body: _buildBody(context, productProvider),
        );
      },
    );
  }

  Widget _buildBody(BuildContext context, ProductProvider productProvider) {
    if (productProvider.isLoadingProducts && productProvider.products.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    if (productProvider.productsError != null &&
        productProvider.products.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                'خطأ: ${productProvider.productsError}',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () => productProvider.loadProducts(),
                child: const Text('إعادة المحاولة'),
              ),
            ],
          ),
        ),
      );
    }

    final products =
        productProvider.products.where((product) => product.isActive).toList();

    if (products.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => productProvider.loadProducts(),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 200),
            Center(child: Text('لا توجد منتجات')),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () => productProvider.loadProducts(),
      child: GridView.builder(
        padding: const EdgeInsets.fromLTRB(12, 16, 12, 24),
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          crossAxisSpacing: 12,
          mainAxisSpacing: 12,
          childAspectRatio: 0.78,
        ),
        itemCount: products.length,
        itemBuilder: (context, index) {
          return _ProductCard(product: products[index]);
        },
      ),
    );
  }
}

class _ProductCard extends StatelessWidget {
  final ProductModel product;

  const _ProductCard({required this.product});

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 4,
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      child: InkWell(
        onTap: () {
          Navigator.of(context).push(
            MaterialPageRoute(
              builder: (_) => ProductDetailScreen(product: product),
            ),
          );
        },
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              flex: 5,
              child: product.imageUrl != null
                  ? OptimizedImage(
                      imageUrl: product.imageUrl!,
                      fit: BoxFit.cover,
                      placeholderColor: const Color(0xFF8B5CF6).withOpacity(0.2),
                      errorWidget: _fallback(),
                    )
                  : _fallback(),
            ),
            Expanded(
              flex: 3,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(10, 10, 10, 10),
                child: Column(
                  children: [
                    Text(
                      product.name,
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: Color(0xFF1F2937),
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        height: 1.2,
                      ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const Spacer(),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      decoration: BoxDecoration(
                        color: const Color(0xFF7C3AED),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        product.packagesCount > 0
                            ? 'عرض الباقات (${product.packagesCount})'
                            : 'عرض الباقات',
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.w700,
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _fallback() {
    return Container(
      color: const Color(0xFF8B5CF6),
      child: const Center(
        child: Icon(
          Icons.sports_esports_rounded,
          size: 48,
          color: Colors.white,
        ),
      ),
    );
  }
}
