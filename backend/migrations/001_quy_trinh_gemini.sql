-- Sửa database ai_news_analyzer cho quy trình phân tích bằng Gemini (01/12/2026)
-- Máy chủ: MariaDB 10.4 (XAMPP). Chạy MỘT lần trong Navicat: mở Query mới trên ai_news_analyzer -> dán -> Run.
-- Nên backup database trước (Navicat: chuột phải ai_news_analyzer -> Dump SQL File -> Structure + Data).

-- 1) Lưu phần giải thích ✓/⚠ của mỗi lần phân tích.
--    Dạng JSON: [{"type":"ok","text":"..."}, {"type":"warn","text":"..."}]
ALTER TABLE `article_analysis`
  ADD COLUMN IF NOT EXISTS `explanations` LONGTEXT
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL
    CHECK (`explanations` IS NULL OR JSON_VALID(`explanations`))
    AFTER `trust_level`;

-- 2) Chống phân tích trùng một URL.
--    Không đặt UNIQUE thẳng lên `url` được: varchar(1000) utf8mb4 = 4000 byte, vượt giới hạn chỉ mục 3072 byte.
--    Backend chuẩn hóa URL rồi lưu SHA-256 (64 ký tự) vào đây. Bài dán tay để NULL (UNIQUE cho phép nhiều NULL).
ALTER TABLE `articles`
  ADD COLUMN IF NOT EXISTS `url_hash` CHAR(64) CHARACTER SET ascii NULL AFTER `url`,
  ADD UNIQUE INDEX IF NOT EXISTS `uq_articles_url_hash` (`url_hash`);

-- 3) Tra nguồn tin theo tên miền (vnexpress.net, tuoitre.vn...) để lấy reliability_score.
ALTER TABLE `sources`
  ADD COLUMN IF NOT EXISTS `domain` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL AFTER `url`,
  ADD UNIQUE INDEX IF NOT EXISTS `uq_sources_domain` (`domain`);

-- Điền domain cho các nguồn đã có từ cột url: bỏ http(s)://, bỏ phần sau dấu "/", bỏ "www."
UPDATE `sources`
SET `domain` = LOWER(
      REGEXP_REPLACE(
        SUBSTRING_INDEX(SUBSTRING_INDEX(REGEXP_REPLACE(`url`, '^[a-zA-Z]+://', ''), '/', 1), ':', 1),
        '^www\\.', ''))
WHERE `domain` IS NULL AND `url` <> '';
