-- إعداد شام كاش يدوي + تلقائي على MySQL
-- 1) أعمدة جديدة
ALTER TABLE `accounts_paymentmethod`
  ADD COLUMN IF NOT EXISTS `code` VARCHAR(32) NOT NULL DEFAULT '';

-- إن رفض MySQL IF NOT EXISTS على ALTER، استخدم بدلاً منه الفحص اليدوي ثم:
-- ALTER TABLE `accounts_paymentmethod` ADD COLUMN `code` VARCHAR(32) NOT NULL DEFAULT '';

ALTER TABLE `accounts_balance_add`
  MODIFY COLUMN `receipt` VARCHAR(100) NULL;

-- أعمدة الطلب التلقائي (نفّذ واحداً واحداً إن ظهر Duplicate)
ALTER TABLE `accounts_balance_add`
  ADD COLUMN `transaction_id` VARCHAR(100) NULL UNIQUE,
  ADD COLUMN `auto_verified` TINYINT(1) NOT NULL DEFAULT 0,
  ADD COLUMN `provider_response` LONGTEXT NOT NULL;

-- إن فشل السطر السابق بسبب أعمدة موجودة، أضف الناقص فقط:
-- ALTER TABLE `accounts_balance_add` ADD COLUMN `transaction_id` VARCHAR(100) NULL UNIQUE;
-- ALTER TABLE `accounts_balance_add` ADD COLUMN `auto_verified` TINYINT(1) NOT NULL DEFAULT 0;
-- ALTER TABLE `accounts_balance_add` ADD COLUMN `provider_response` LONGTEXT NOT NULL;

-- توسيع address إن كان قصيراً
ALTER TABLE `accounts_paymentmethod`
  MODIFY COLUMN `address` VARCHAR(255) NOT NULL;

-- 2) طرق الدفع
UPDATE `accounts_paymentmethod`
SET `name` = 'شام كاش (يدوي)',
    `code` = 'shamcash',
    `details` = 'حوّل عبر شام كاش ثم ارفع صورة الإيصال للمراجعة اليدوية'
WHERE `name` LIKE '%شام%' AND (`code` = '' OR `code` IS NULL OR `code` = 'shamcash')
LIMIT 1;

INSERT INTO `accounts_paymentmethod` (`name`, `address`, `details`, `discount_percentage`, `code`)
SELECT 'شام كاش (تلقائي)', '', 'حوّل عبر شام كاش ثم أدخل رقم العملية ليُشحن رصيدك فوراً', 0, 'shamcash_auto'
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM `accounts_paymentmethod` WHERE `code` = 'shamcash_auto'
);

-- 3) سجّل migration في Django إن رفعت الملفات
-- INSERT IGNORE INTO django_migrations (app, name, applied)
-- VALUES ('accounts', '0009_shamcash_auto_fields', NOW());
