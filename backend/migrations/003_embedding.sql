-- Lưu vector embedding (Gemini) của mỗi bài để tìm bài tương tự (06/12/2026)
-- Máy chủ: MariaDB 10.4 (XAMPP). Chạy sau 001 (và 002 nếu có). Chạy lại nhiều lần không lỗi.
-- Bảng similar_articles đã có sẵn trong ai_news_analyzer.sql, không sửa.

CREATE TABLE IF NOT EXISTS `article_embeddings` (
  `article_id` bigint UNSIGNED NOT NULL,
  `model` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `dims` int UNSIGNED NOT NULL,
  -- Mảng số JSON: [0.0123, -0.045, ...] có `dims` phần tử
  `vector` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL CHECK (JSON_VALID(`vector`)),
  `created_at` timestamp NOT NULL DEFAULT current_timestamp,
  PRIMARY KEY (`article_id`) USING BTREE,
  CONSTRAINT `fk_embedding_article` FOREIGN KEY (`article_id`) REFERENCES `articles` (`article_id`)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
