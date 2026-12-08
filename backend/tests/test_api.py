"""Kiểm thử đăng nhập và lưu kết quả phân tích qua API thật + MySQL.

Dùng database RIÊNG `ai_news_analyzer_test`: mỗi lần chạy xóa đi tạo lại từ ai_news_analyzer.sql
+ migrations/001, 003. KHÔNG bao giờ đụng vào database thật (tên DB được cố định và kiểm tra trong code).
MySQL chưa bật thì các test này tự bỏ qua (skip), 19 test cũ vẫn chạy bình thường.
"""
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

import pymysql
from fastapi.testclient import TestClient
from pymysql.constants import CLIENT

from app import db, deps, main
from app.config import get_settings
from app.services import auth, fetcher, gemini, storage

TEST_DB = "ai_news_analyzer_test"
ROOT = Path(__file__).resolve().parent.parent
SETTINGS = replace(get_settings(), db_name=TEST_DB, jwt_secret="test-secret-chi-dung-cho-kiem-thu-0123456789", use_mock_ai=True)


def setUpModule():
    assert SETTINGS.db_name == TEST_DB and TEST_DB.endswith("_test")
    try:
        conn = pymysql.connect(host=SETTINGS.db_host, port=SETTINGS.db_port, user=SETTINGS.db_user,
                               password=SETTINGS.db_password, charset="utf8mb4", connect_timeout=3,
                               client_flag=CLIENT.MULTI_STATEMENTS)
    except pymysql.MySQLError as e:
        raise unittest.SkipTest(f"Không kết nối được MySQL: {e}")
    with conn, conn.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS `{TEST_DB}`")
        cur.execute(f"CREATE DATABASE `{TEST_DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute(f"USE `{TEST_DB}`")
        for f in ("ai_news_analyzer.sql", "migrations/001_quy_trinh_gemini.sql", "migrations/003_embedding.sql",
                  "migrations/003_embedding.sql"):   # 003 chạy 2 lần: phải chạy lại được không lỗi
            cur.execute((ROOT / f).read_text(encoding="utf-8"))
            while cur.nextset():
                pass
        # Dump chỉ có cấu trúc: thêm vài chuyên mục và một nguồn đã chấm điểm
        cur.execute("INSERT INTO categories (name, status) VALUES ('Kinh tế','active'), ('Công nghệ','active'), "
                    "('Xã hội','active'), ('Thể thao','inactive')")
        cur.execute("INSERT INTO sources (name, url, domain, reliability_score) "
                    "VALUES ('Báo Mẫu', 'https://baomau.vn', 'baomau.vn', 88)")
        conn.commit()


def query(sql, args=()):
    with db.connection(SETTINGS) as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        conn.commit()
        return cur.fetchall()


class ApiTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(deps, "settings", SETTINGS)
        p.start()
        self.addCleanup(p.stop)
        self.client = TestClient(main.app)

    def register(self, email, password="matkhau123"):
        r = self.client.post("/api/auth/register", json={"full_name": "Người Thử", "email": email, "password": password})
        self.assertEqual(r.status_code, 201, r.text)
        return r.json()

    def bearer(self, token):
        return {"Authorization": f"Bearer {token}"}


class TestAuth(ApiTest):
    def test_register_login_me(self):
        reg = self.register("  Moi@Test.VN ")
        self.assertEqual(reg["user"]["email"], "moi@test.vn")
        self.assertEqual(reg["user"]["role"], "user")
        self.assertNotIn("password", reg["user"])
        stored = query("SELECT password FROM users WHERE email = %s", ("moi@test.vn",))[0]["password"]
        self.assertTrue(stored.startswith("$2"))   # đã băm bcrypt, không lưu mật khẩu gốc

        r = self.client.post("/api/auth/login", json={"email": "moi@test.vn", "password": "matkhau123"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("password", r.json()["user"])
        me = self.client.get("/api/auth/me", headers=self.bearer(r.json()["token"]))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["email"], "moi@test.vn")
        self.assertNotIn("password", me.json()["user"])

    def test_register_rejects_duplicate_and_bad_input(self):
        self.register("trung@test.vn")
        self.assertEqual(self.client.post("/api/auth/register", json={
            "full_name": "A", "email": "TRUNG@test.vn", "password": "matkhau123"}).status_code, 409)
        for bad in ({"full_name": "A", "email": "khong-phai-email", "password": "matkhau123"},
                    {"full_name": "A", "email": "a@b.vn", "password": "ngan"},
                    {"full_name": "  ", "email": "a@b.vn", "password": "matkhau123"}):
            self.assertEqual(self.client.post("/api/auth/register", json=bad).status_code, 422, bad)

    def test_wrong_password_and_unknown_email(self):
        self.register("sai@test.vn")
        for body in ({"email": "sai@test.vn", "password": "sai-mat-khau"},
                     {"email": "khongco@test.vn", "password": "matkhau123"}):
            self.assertEqual(self.client.post("/api/auth/login", json=body).status_code, 401)

    def test_blocked_user(self):
        token = self.register("khoa@test.vn")["token"]
        query("UPDATE users SET status = 'blocked' WHERE email = %s", ("khoa@test.vn",))
        r = self.client.post("/api/auth/login", json={"email": "khoa@test.vn", "password": "matkhau123"})
        self.assertEqual(r.status_code, 403)
        # token cấp trước khi bị khóa cũng hết dùng được
        self.assertEqual(self.client.get("/api/auth/me", headers=self.bearer(token)).status_code, 401)

    def test_bad_tokens(self):
        user_id = self.register("token@test.vn")["user"]["user_id"]
        forged = auth.make_token(user_id, replace(SETTINGS, jwt_secret="khoa-gia-mao-cung-du-dai-32-byte-0123456789"))
        import jwt
        expired = jwt.encode({"sub": str(user_id), "exp": 1}, SETTINGS.jwt_secret, algorithm="HS256")
        for headers in ({}, self.bearer("abc.def.ghi"), self.bearer(forged), self.bearer(expired)):
            self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401, headers)

    def test_seed_is_idempotent(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("seed", ROOT / "scripts" / "seed.py")
        seed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(seed)
        with db.connection(SETTINGS) as conn:
            seed.seed(conn)
            seed.seed(conn)
        rows = query("SELECT email, role FROM users WHERE email IN ('admin@ainews.vn', 'user@ainews.vn') ORDER BY email")
        self.assertEqual([(r["email"], r["role"]) for r in rows], [("admin@ainews.vn", "admin"), ("user@ainews.vn", "user")])
        r = self.client.post("/api/auth/login", json={"email": "admin@ainews.vn", "password": "admin123"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["user"]["role"], "admin")


class TestNormalizeUrl(unittest.TestCase):
    def test_same_article_same_hash(self):
        base = "https://baomau.vn/kinh-te/bai-1?id=5"
        for v in ("https://BaoMau.vn/kinh-te/bai-1/?id=5#binh-luan",
                  "https://baomau.vn/kinh-te/bai-1?utm_source=fb&id=5&UTM_campaign=x"):
            self.assertEqual(storage.normalize_url(v), base)
            self.assertEqual(storage.url_hash(v), storage.url_hash(base))
        self.assertEqual(len(storage.url_hash(base)), 64)
        self.assertNotEqual(storage.url_hash(base), storage.url_hash("https://baomau.vn/kinh-te/bai-1?id=6"))


class TestAnalyzeStorage(ApiTest):
    TEXT = ("Chính phủ công bố gói hỗ trợ doanh nghiệp nhỏ gồm giảm thuế và vay ưu đãi. "
            "Theo phóng viên, số liệu được dẫn từ Bộ Tài chính ngày 06/11/2026.")

    def setUp(self):
        super().setUp()
        self.token = self.register(f"phantich{id(self)}@test.vn")["token"]
        self.user_id = self.client.get("/api/auth/me", headers=self.bearer(self.token)).json()["user"]["user_id"]

    def analyze(self, body, token=None):
        return self.client.post("/api/analyze", json=body, headers=self.bearer(token or self.token))

    def fake_article(self, url, domain="baomau.vn", author="Nguyễn Văn A"):
        return fetcher.FetchedArticle(url=url, domain=domain, title="Tiêu đề bài thử", text="Nội dung kinh tế " * 40,
                                      author=author, published_at="2026-11-06T08:00:00+07:00")

    def test_requires_login(self):
        self.assertEqual(self.client.post("/api/analyze", json={"text": self.TEXT}).status_code, 401)
        self.assertEqual(self.analyze({"text": self.TEXT}, token="sai.token.roi").status_code, 401)

    def test_text_saved_in_one_go(self):
        r = self.analyze({"text": self.TEXT})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual(d["model_name"], "mock-ai")
        self.assertEqual(d["category_prediction"], "Kinh tế")
        art = query("SELECT a.url_hash, a.source_id, c.name FROM articles a JOIN categories c "
                    "ON c.category_id = a.category_id WHERE a.article_id = %s", (d["article_id"],))[0]
        self.assertEqual((art["url_hash"], art["source_id"], art["name"]), (None, None, "Kinh tế"))
        an = query("SELECT article_id, trust_score, explanations FROM article_analysis WHERE analysis_id = %s",
                   (d["analysis_id"],))[0]
        self.assertEqual((an["article_id"], int(an["trust_score"])), (d["article_id"], d["trust_score"]))
        import json
        self.assertEqual(json.loads(an["explanations"]), d["explanations"])
        hist = query("SELECT article_id, analysis_id FROM analysis_history WHERE user_id = %s", (self.user_id,))
        self.assertEqual(list(hist), [{"article_id": d["article_id"], "analysis_id": d["analysis_id"]}])

    def test_url_cached_no_second_ai_call(self):
        url = "https://baomau.vn/bai-cache"
        with mock.patch.object(fetcher, "fetch_article", return_value=self.fake_article(url)) as fetch,              mock.patch.object(gemini, "analyze_with_ai", wraps=gemini.analyze_with_ai) as ai:
            first = self.analyze({"url": url}).json()
            other = self.register("nguoikhac@test.vn")["token"]
            again = self.analyze({"url": url + "/?utm_source=zalo#top"}, token=other)
        self.assertEqual(again.status_code, 200, again.text)
        self.assertEqual((fetch.call_count, ai.call_count), (1, 1))   # lần 2 không tải lại, không gọi AI
        second = again.json()
        self.assertEqual(first["source_score"], 88)                    # lấy từ sources.reliability_score
        for k in ("article_id", "analysis_id", "trust_score", "summary", "keywords", "explanations", "criteria"):
            self.assertEqual(first[k], second[k], k)
        self.assertEqual(second["article"]["author"], "Nguyễn Văn A")
        rows = query("SELECT COUNT(*) n FROM analysis_history WHERE article_id = %s", (first["article_id"],))
        self.assertEqual(rows[0]["n"], 2)                               # mỗi người một dòng lịch sử
        self.assertEqual(query("SELECT COUNT(*) n FROM authors WHERE name = 'Nguyễn Văn A'")[0]["n"], 1)
        self.assertEqual(query("SELECT url FROM articles WHERE article_id = %s", (first["article_id"],))[0]["url"], url)

    def test_similar_from_other_source(self):
        text = "Ngân hàng trung ương giảm lãi suất điều hành thêm nửa điểm phần trăm từ tháng mười hai. " * 5
        art = lambda url, domain: fetcher.FetchedArticle(url=url, domain=domain, title="Giảm lãi suất", text=text,
                                                         author="Lê B", published_at="")
        with mock.patch.object(fetcher, "fetch_article", return_value=art("https://baomau.vn/lai-suat", "baomau.vn")):
            first = self.analyze({"url": "https://baomau.vn/lai-suat"}).json()
        with mock.patch.object(fetcher, "fetch_article", return_value=art("https://khac.example/ls", "khac.example")):
            second = self.analyze({"url": "https://khac.example/ls"}).json()
        self.assertIn(first["article_id"], [x["article_id"] for x in second["similar"]])
        self.assertEqual(second["crosscheck_score"], 100)   # nội dung trùng hẳn, nguồn khác
        self.assertEqual(query("SELECT model, dims FROM article_embeddings WHERE article_id = %s",
                               (second["article_id"],)), [{"model": "mock-embedding", "dims": 768}])
        pairs = {(r["article_id"], r["similar_article_id"]) for r in query("SELECT * FROM similar_articles")}
        self.assertLessEqual({(second["article_id"], first["article_id"]), (first["article_id"], second["article_id"])}, pairs)
        # Văn bản dán tay không bao giờ là bài tương tự của bài khác (có thể là văn bản riêng tư)
        pasted = self.analyze({"text": text}).json()
        targets = {r["similar_article_id"] for r in query("SELECT similar_article_id FROM similar_articles")}
        self.assertNotIn(pasted["article_id"], targets)
        self.assertIn(first["article_id"], [x["article_id"] for x in pasted["similar"]])

    def test_new_domain_creates_source_50(self):
        url = "https://bao-moi.example/tin-1"
        with mock.patch.object(fetcher, "fetch_article", return_value=self.fake_article(url, "bao-moi.example", "")):
            d = self.analyze({"url": url}).json()
        self.assertEqual(d["source_score"], 50)
        src = query("SELECT reliability_score FROM sources WHERE domain = 'bao-moi.example'")
        self.assertEqual([float(r["reliability_score"]) for r in src], [50.0])
        self.assertIsNone(query("SELECT author_id FROM articles WHERE article_id = %s", (d["article_id"],))[0]["author_id"])

    def test_only_active_categories(self):
        with db.connection(SETTINGS) as conn:
            self.assertEqual(list(storage.active_categories(conn)), ["Kinh tế", "Công nghệ", "Xã hội"])

    def test_failed_save_rolls_back_everything(self):
        from app.services import analyzer
        from app.schemas import AnalyzeRequest
        url = "https://rollback.example/bai"
        with mock.patch.object(fetcher, "fetch_article", return_value=self.fake_article(url, "rollback.example")):
            res, art, _vector = analyzer.analyze_full(AnalyzeRequest(url=url), SETTINGS, ["Kinh tế"])
        before = query("SELECT COUNT(*) n FROM articles")[0]["n"]
        with db.connection(SETTINGS) as conn, self.assertRaises(pymysql.err.IntegrityError):
            storage.save(conn, 99999999, url, res, art, {"Kinh tế": 1})   # user không tồn tại -> lỗi ở bước cuối
        self.assertEqual(query("SELECT COUNT(*) n FROM articles")[0]["n"], before)
        self.assertEqual(query("SELECT COUNT(*) n FROM sources WHERE domain = 'rollback.example'")[0]["n"], 0)


if __name__ == "__main__":
    unittest.main()
