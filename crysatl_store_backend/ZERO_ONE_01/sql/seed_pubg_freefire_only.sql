-- ============================================================
-- Crystal Store: ببجي + فري فاير فقط (4reply) — MySQL/MariaDB
-- يضيف أعمدة المزود إن ناقصة، يمسح الكتالوج القديم، ثم يعيد البناء
-- ============================================================

START TRANSACTION;

-- 1) أعمدة 4reply (migration 0009) — تجاهل الخطأ إن كانت موجودة مسبقاً
-- نفّذ هذين السطرين لوحدهما أولاً إن لزم، أو استخدم الإجراء الشرطي تحت

SET @db := DATABASE();

SET @sql := (
  SELECT IF(
    EXISTS(
      SELECT 1 FROM information_schema.COLUMNS
      WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'products_package' AND COLUMN_NAME = 'provider'
    ),
    'SELECT 1',
    'ALTER TABLE `products_package` ADD COLUMN `provider` VARCHAR(20) NOT NULL DEFAULT ''fourreply'''
  )
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql := (
  SELECT IF(
    EXISTS(
      SELECT 1 FROM information_schema.COLUMNS
      WHERE TABLE_SCHEMA = @db AND TABLE_NAME = 'products_package' AND COLUMN_NAME = 'provider_product_id'
    ),
    'SELECT 1',
    'ALTER TABLE `products_package` ADD COLUMN `provider_product_id` VARCHAR(100) NOT NULL DEFAULT '''''
  )
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- 2) مسح الكتالوج (بدون جداول قد لا توجد على السيرفر)
SET FOREIGN_KEY_CHECKS = 0;

DELETE FROM `orders_orderdetails`;
DELETE FROM `products_package`;
DELETE FROM `products_product`;
DELETE FROM `products_category`;

SET FOREIGN_KEY_CHECKS = 1;

-- 3) الفئات
INSERT INTO `products_category`
  (`name`, `ordering`, `image`, `input_label`, `input_placeholder`, `parent_category_id`)
VALUES
  ('ببجي موبايل', 1, NULL, 'آيدي اللاعب', 'أدخل آيدي ببجي', NULL);
SET @cat_pubg := LAST_INSERT_ID();

INSERT INTO `products_category`
  (`name`, `ordering`, `image`, `input_label`, `input_placeholder`, `parent_category_id`)
VALUES
  ('فري فاير', 2, NULL, 'آيدي اللاعب', 'أدخل آيدي فري فاير', NULL);
SET @cat_ff := LAST_INSERT_ID();

-- 4) المنتجات
INSERT INTO `products_product`
  (`name`, `description`, `coins_price`, `image`, `is_active`, `created_at`,
   `category_id`, `min_custom_quantity`, `max_custom_quantity`, `allow_decimal_qty`)
VALUES
  ('ببجي موبايل', 'شحن شدات ببجي عبر كود مخزون 4reply', NULL,
   'photos/product_images/placeholder.png', 1, UTC_TIMESTAMP(), @cat_pubg, NULL, NULL, 0);
SET @prod_pubg := LAST_INSERT_ID();

INSERT INTO `products_product`
  (`name`, `description`, `coins_price`, `image`, `is_active`, `created_at`,
   `category_id`, `min_custom_quantity`, `max_custom_quantity`, `allow_decimal_qty`)
VALUES
  ('فري فاير', 'شحن جواهر فري فاير بكود مخزون 4reply', NULL,
   'photos/product_images/placeholder.png', 1, UTC_TIMESTAMP(), @cat_ff, NULL, NULL, 0);
SET @prod_ff := LAST_INSERT_ID();

-- 5) الباقات
INSERT INTO `products_package`
  (`name`, `description`, `quantity`, `price`, `image`, `is_active`, `is_custom`,
   `denomination_id`, `product_id`, `provider`, `provider_product_id`)
VALUES
  ('شدات 10',   'شحن عبر كود مخزون 4reply', 10,   0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-10'),
  ('شدات 60',   'شحن عبر كود مخزون 4reply', 60,   0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-60'),
  ('شدات 325',  'شحن عبر كود مخزون 4reply', 325,  0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-325'),
  ('شدات 660',  'شحن عبر كود مخزون 4reply', 660,  0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-660'),
  ('شدات 1800', 'شحن عبر كود مخزون 4reply', 1800, 0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-1800'),
  ('شدات 3850', 'شحن عبر كود مخزون 4reply', 3850, 0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-3850'),
  ('شدات 8100', 'شحن عبر كود مخزون 4reply', 8100, 0.0100, NULL, 1, 0, NULL, @prod_pubg, 'fourreply', 'uc:uc-8100'),
  ('110 جوهرة (100+10)',    'شحن بكود مخزون 4reply', 1, 0.0100, NULL, 1, 0, NULL, @prod_ff, 'fourreply', 'freefire:pin-100'),
  ('231 جوهرة (210+21)',    'شحن بكود مخزون 4reply', 1, 0.0100, NULL, 1, 0, NULL, @prod_ff, 'fourreply', 'freefire:pin-210'),
  ('583 جوهرة (530+53)',    'شحن بكود مخزون 4reply', 1, 0.0100, NULL, 1, 0, NULL, @prod_ff, 'fourreply', 'freefire:pin-530'),
  ('1188 جوهرة (1080+108)', 'شحن بكود مخزون 4reply', 1, 0.0100, NULL, 1, 0, NULL, @prod_ff, 'fourreply', 'freefire:pin-1080'),
  ('2420 جوهرة (2200+220)', 'شحن بكود مخزون 4reply', 1, 0.0100, NULL, 1, 0, NULL, @prod_ff, 'fourreply', 'freefire:pin-2200');

COMMIT;
