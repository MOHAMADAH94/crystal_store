import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/product_provider.dart';
import '../../providers/auth_provider.dart';
import '../../models/product_model.dart';
import '../../widgets/app_drawer.dart';
import '../../widgets/optimized_image.dart';
import '../../utils/profit_rates.dart';
import 'package_order_screen.dart';

class ProductDetailScreen extends StatefulWidget {
  final ProductModel product;

  const ProductDetailScreen({super.key, required this.product});

  @override
  State<ProductDetailScreen> createState() => _ProductDetailScreenState();
}

class _ProductDetailScreenState extends State<ProductDetailScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<ProductProvider>(
        context,
        listen: false,
      ).loadPackages(productId: widget.product.id);
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      endDrawer: const AppDrawer(),
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.of(context).pop(),
        ),
        actions: [
          Builder(
            builder:
                (context) => IconButton(
                  icon: const Icon(Icons.menu),
                  onPressed: () {
                    Scaffold.of(context).openEndDrawer();
                  },
                ),
          ),
        ],
        title: Text(widget.product.name),
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          await Provider.of<ProductProvider>(
            context,
            listen: false,
          ).loadPackages(productId: widget.product.id);
        },
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (widget.product.imageUrl != null)
                OptimizedImage(
                  imageUrl: widget.product.imageUrl!,
                  height: 250,
                  fit: BoxFit.cover,
                  errorWidget: Container(
                    height: 250,
                    color: Colors.grey[300],
                    child: const Icon(Icons.image_not_supported, size: 60),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.product.name,
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      widget.product.description,
                      style: Theme.of(context).textTheme.bodyLarge,
                    ),
                    if (widget.product.coinsPrice != null) ...[
                      const SizedBox(height: 16),
                      Text(
                        'سعر العملة: ${widget.product.coinsPrice} لكل دولار',
                        style: TextStyle(fontSize: 14, color: Colors.grey[700]),
                      ),
                    ],
                    const SizedBox(height: 24),
                    Text(
                      'الباقات المتاحة',
                      style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 16),
                    Consumer<ProductProvider>(
                      builder: (context, productProvider, _) {
                        if (productProvider.isLoadingPackages &&
                            productProvider.packages.isEmpty) {
                          return const Center(
                            child: CircularProgressIndicator(),
                          );
                        }

                        if (productProvider.packagesError != null &&
                            productProvider.packages.isEmpty) {
                          return Column(
                            children: [
                              Text(
                                'خطأ: ${productProvider.packagesError}',
                                textAlign: TextAlign.center,
                              ),
                              const SizedBox(height: 12),
                              ElevatedButton(
                                onPressed: () {
                                  productProvider.loadPackages(
                                    productId: widget.product.id,
                                  );
                                },
                                child: const Text('إعادة المحاولة'),
                              ),
                            ],
                          );
                        }

                        final packages = productProvider.packages
                            .where((p) => p.product.id == widget.product.id)
                            .toList();

                        if (packages.isEmpty) {
                          return const Center(
                            child: Text('لا توجد باقات متاحة'),
                          );
                        }

                        return Card(
                          margin: EdgeInsets.zero,
                          clipBehavior: Clip.antiAlias,
                          child: ListView.separated(
                            shrinkWrap: true,
                            physics: const NeverScrollableScrollPhysics(),
                            itemCount: packages.length,
                            separatorBuilder: (_, __) =>
                                const Divider(height: 1),
                            itemBuilder: (context, index) {
                              return _PackageRow(package: packages[index]);
                            },
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _PackageRow extends StatelessWidget {
  final PackageModel package;

  const _PackageRow({required this.package});

  double _calculateFinalPrice(AuthProvider authProvider) {
    final userProfile = authProvider.userProfile;
    final qty = package.isCustom ? 1.0 : package.quantity.toDouble();
    return ProfitRates.calculateFinalPrice(
      isCustom: package.isCustom,
      coinsPrice: package.product.coinsPrice,
      quantity: qty,
      packagePrice: package.price,
      level: userProfile?.level,
      currency: userProfile?.currency,
      exchangeRate: authProvider.exchangeRate,
    );
  }

  void _openOrder(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => PackageOrderScreen(package: package),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: () => _openOrder(context),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 10),
        child: Row(
          children: [
            Expanded(
              child: Text(
                package.name,
                style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 14,
                  color: Color(0xFF1F2937),
                ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
            ),
            Consumer<AuthProvider>(
              builder: (context, authProvider, _) {
                final finalPrice = _calculateFinalPrice(authProvider);
                if (!package.isCustom && finalPrice <= 0) {
                  return const SizedBox.shrink();
                }

                return Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  child: Text(
                    finalPrice.toStringAsFixed(2),
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF7C3AED),
                    ),
                  ),
                );
              },
            ),
            SizedBox(
              height: 34,
              child: ElevatedButton(
                onPressed: () => _openOrder(context),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF7C3AED),
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  minimumSize: Size.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  textStyle: const TextStyle(
                    fontFamily: 'AlinmaSans',
                    fontWeight: FontWeight.w600,
                    fontSize: 12,
                  ),
                ),
                child: const Text('شراء'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
