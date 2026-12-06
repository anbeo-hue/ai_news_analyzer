-- Dữ liệu mẫu cho ai_news_analyzer (01/12/2026). Chạy SAU file 001_quy_trinh_gemini.sql.
-- Chạy lại nhiều lần cũng không sao: dòng đã có thì cập nhật, không tạo trùng.

SET NAMES utf8mb4;

-- ============ 1) CHUYÊN MỤC ============
-- Tên trùng với dòng đã có thì bỏ qua (cột name là UNIQUE).
INSERT IGNORE INTO `categories` (`name`, `description`, `status`) VALUES
  ('Kinh tế',   'Tài chính, thị trường, chính sách kinh tế', 'active'),
  ('Công nghệ', 'Khoa học, công nghệ và trí tuệ nhân tạo',   'active'),
  ('Sức khỏe',  'Y tế, bệnh tật và chăm sóc sức khỏe',       'active'),
  ('Xã hội',    'Đời sống, dân sinh, các vấn đề xã hội',     'active'),
  ('Thế giới',  'Tin quốc tế',                               'active'),
  ('Giáo dục',  'Giáo dục, tuyển sinh, học đường',           'active'),
  ('Thể thao',  'Bóng đá và các môn thể thao',               'active'),
  ('Pháp luật', 'An ninh, trật tự và pháp luật',             'active');

-- ============ 2) NGUỒN TIN ============
-- reliability_score chấm theo NHÓM (quy tắc giải thích được khi bảo vệ), admin chỉnh lại được:
--   90  cơ quan báo chí, thông tấn của Đảng và Nhà nước
--   85  báo điện tử lớn có giấy phép báo chí
--   80  báo, tạp chí chuyên ngành
--   60  trang tổng hợp tin (đăng lại bài của báo khác)
--   25  mạng xã hội, video do người dùng tự đăng
INSERT INTO `sources` (`name`, `url`, `domain`, `description`, `source_type`, `reliability_score`, `status`) VALUES
  ('Báo Nhân Dân',              'https://nhandan.vn',        'nhandan.vn',        'Cơ quan trung ương của Đảng Cộng sản Việt Nam', 'Báo chính thống', 90, 'active'),
  ('Báo Điện tử Chính phủ',     'https://baochinhphu.vn',    'baochinhphu.vn',    'Cơ quan ngôn luận của Chính phủ',               'Báo chính thống', 90, 'active'),
  ('VietnamPlus (TTXVN)',       'https://www.vietnamplus.vn','vietnamplus.vn',    'Báo điện tử của Thông tấn xã Việt Nam',         'Báo chính thống', 90, 'active'),
  ('VTV News',                  'https://vtv.vn',            'vtv.vn',            'Báo điện tử của Đài Truyền hình Việt Nam',      'Báo chính thống', 90, 'active'),
  ('VOV',                       'https://vov.vn',            'vov.vn',            'Báo điện tử của Đài Tiếng nói Việt Nam',        'Báo chính thống', 90, 'active'),
  ('VnExpress',                 'https://vnexpress.net',     'vnexpress.net',     'Báo điện tử',                                   'Báo điện tử',     85, 'active'),
  ('Tuổi Trẻ',                  'https://tuoitre.vn',        'tuoitre.vn',        'Báo Tuổi Trẻ',                                  'Báo điện tử',     85, 'active'),
  ('Thanh Niên',                'https://thanhnien.vn',      'thanhnien.vn',      'Báo Thanh Niên',                                'Báo điện tử',     85, 'active'),
  ('Dân trí',                   'https://dantri.com.vn',     'dantri.com.vn',     'Báo điện tử Dân trí',                           'Báo điện tử',     85, 'active'),
  ('VietNamNet',                'https://vietnamnet.vn',     'vietnamnet.vn',     'Báo VietNamNet',                                'Báo điện tử',     85, 'active'),
  ('Tiền Phong',                'https://tienphong.vn',      'tienphong.vn',      'Báo Tiền Phong',                                'Báo điện tử',     85, 'active'),
  ('Lao Động',                  'https://laodong.vn',        'laodong.vn',        'Báo Lao Động',                                  'Báo điện tử',     85, 'active'),
  ('Znews',                     'https://znews.vn',          'znews.vn',          'Báo điện tử Tri thức - Znews',                  'Báo điện tử',     85, 'active'),
  ('VnEconomy',                 'https://vneconomy.vn',      'vneconomy.vn',      'Tạp chí Kinh tế Việt Nam',                      'Tạp chí',         80, 'active'),
  ('Sức khỏe & Đời sống',       'https://suckhoedoisong.vn', 'suckhoedoisong.vn', 'Báo của Bộ Y tế',                               'Báo chuyên ngành',80, 'active'),
  ('Báo Mới',                   'https://baomoi.com',        'baomoi.com',        'Trang tổng hợp tin từ nhiều báo',               'Trang tổng hợp',  60, 'active'),
  ('Facebook',                  'https://www.facebook.com',  'facebook.com',      'Mạng xã hội, nội dung do người dùng đăng',      'Mạng xã hội',     25, 'active'),
  ('TikTok',                    'https://www.tiktok.com',    'tiktok.com',        'Mạng xã hội video',                             'Mạng xã hội',     25, 'active'),
  ('YouTube',                   'https://www.youtube.com',   'youtube.com',       'Nền tảng video do người dùng đăng',             'Mạng xã hội',     25, 'active')
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`), `url` = VALUES(`url`), `description` = VALUES(`description`),
  `source_type` = VALUES(`source_type`), `reliability_score` = VALUES(`reliability_score`), `status` = VALUES(`status`);

-- ============ 3) TÀI KHOẢN DEMO ============
-- Mật khẩu đã băm bằng bcrypt (admin123 / user1234). Email đã có thì cập nhật lại mật khẩu băm.
INSERT INTO `users` (`full_name`, `email`, `password`, `role`, `status`) VALUES
  ('Quản trị viên',   'admin@ainews.vn', '$2b$12$PHNUJWI/B8zr4z4Z/Z03meErTpS5XHyBmJ0yiqREnkPrSXIraSLwa', 'admin', 'active'),
  ('Nguyễn Minh Anh', 'user@ainews.vn',  '$2b$12$UMrTIfENyhJjZgmCudtYd.xFWd8fpSp3H7ARnkwxqPdQ1EiCYRrZ6', 'user',  'active')
ON DUPLICATE KEY UPDATE
  `password` = VALUES(`password`), `role` = VALUES(`role`), `status` = 'active';

-- ============ KIỂM TRA ============
SELECT `category_id`, `name`, `status` FROM `categories` ORDER BY `category_id`;
SELECT `source_id`, `name`, `domain`, `reliability_score` FROM `sources` ORDER BY `reliability_score` DESC;
SELECT `user_id`, `email`, `role`, LEFT(`password`, 7) AS `kieu_mat_khau` FROM `users`;
