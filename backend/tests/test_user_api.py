"""Nhóm A: lịch sử, bookmark, báo cáo, chi tiết bài, hồ sơ, đổi mật khẩu, dashboard.
Chạy trên database riêng ai_news_analyzer_test (dựng lại trong setUpModule của test_api)."""
import unittest
from unittest import mock

from test_api import ApiTest, query, setUpModule  # noqa: F401  (setUpModule: dựng lại database test)

from app.services import fetcher

TEXT = ("Chính phủ công bố gói hỗ trợ doanh nghiệp nhỏ gồm giảm thuế và vay ưu đãi. "
        "Theo phóng viên, số liệu được dẫn từ Bộ Tài chính ngày 06/11/2026.")


class UserApiTest(ApiTest):
    """Hai người dùng A, B. A phân tích 1 bài URL và 1 bài dán tay."""

    n = 0

    def setUp(self):
        super().setUp()
        UserApiTest.n += 1
        self.a = self.register(f"a{self.n}@test.vn")
        self.b = self.register(f"b{self.n}@test.vn")
        url = f"https://baomau.vn/kinh-te/bai-{self.n}"
        art = fetcher.FetchedArticle(url=url, domain="baomau.vn", title=f"Bài URL {self.n}",
                                     text="Nội dung kinh tế doanh nghiệp thuế " * 30, author="Tác Giả",
                                     published_at="2026-11-06")
        with mock.patch.object(fetcher, "fetch_article", return_value=art):
            self.url_art = self.post_ok("/api/analyze", {"url": url}, self.a)
        self.text_art = self.post_ok("/api/analyze", {"text": TEXT + f" Bài số {self.n}."}, self.a)

    def h(self, who):
        return self.bearer(who["token"])

    def post_ok(self, path, body, who):
        r = self.client.post(path, json=body, headers=self.h(who))
        self.assertIn(r.status_code, (200, 201), r.text)
        return r.json()

    def get(self, path, who, status=200):
        r = self.client.get(path, headers=self.h(who))
        self.assertEqual(r.status_code, status, r.text)
        return r.json()


class TestHistory(UserApiTest):
    def test_only_own_history(self):
        mine = self.get("/api/history", self.a)
        self.assertEqual(mine["total"], 2)
        self.assertEqual({x["article_id"] for x in mine["items"]},
                         {self.url_art["article_id"], self.text_art["article_id"]})
        self.assertEqual(mine["items"][0]["article"]["analysis"]["trust_score"], self.text_art["trust_score"])
        self.assertEqual(self.get("/api/history", self.b)["total"], 0)   # B không thấy lịch sử của A

        hid = mine["items"][0]["history_id"]
        self.assertEqual(self.client.delete(f"/api/history/{hid}", headers=self.h(self.b)).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/history/{hid}", headers=self.h(self.a)).status_code, 200)
        self.assertEqual(self.get("/api/history", self.a)["total"], 1)

    def test_pagination(self):
        p = self.get("/api/history?page=2&page_size=1", self.a)
        self.assertEqual((p["total"], p["page"], p["page_size"], len(p["items"])), (2, 2, 1, 1))
        self.assertEqual(self.get("/api/history?page=3&page_size=1", self.a)["items"], [])
        self.assertEqual(self.get("/api/history?page_size=20", self.a)["page_size"], 20)
        for bad in ("page=0", "page_size=0", "page_size=101", "page=abc"):
            self.get(f"/api/history?{bad}", self.a, status=422)

    def test_search_by_title(self):
        title = self.url_art["article"]["title"]   # "Bài URL <n>"
        r = self.client.get("/api/history", params={"q": title.lower()}, headers=self.h(self.a)).json()
        self.assertEqual(([x["article_id"] for x in r["items"]], r["total"]), ([self.url_art["article_id"]], 1))
        self.assertEqual(self.client.get("/api/history", params={"q": "100%"}, headers=self.h(self.a)).json()["total"], 0)
        self.assertEqual(self.client.get("/api/history", params={"q": title}, headers=self.h(self.b)).json()["total"], 0)
        p = self.client.get("/api/history", params={"q": title, "page": 2, "page_size": 1}, headers=self.h(self.a)).json()
        self.assertEqual((p["total"], p["page"], p["items"]), (1, 2, []))   # total đếm theo bộ lọc, không theo cả lịch sử

    def test_requires_login(self):
        for path in ("/api/history", "/api/bookmarks", "/api/reports/mine", "/api/dashboard",
                     f"/api/articles/{self.url_art['article_id']}"):
            self.assertEqual(self.client.get(path).status_code, 401, path)


class TestBookmarks(UserApiTest):
    def test_add_twice_list_remove(self):
        aid = self.url_art["article_id"]
        for _ in range(2):   # lưu lần 2 không lỗi, không tạo dòng trùng
            r = self.client.post("/api/bookmarks", json={"article_id": aid}, headers=self.h(self.a))
            self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(query("SELECT COUNT(*) n FROM bookmarks WHERE article_id = %s", (aid,))[0]["n"], 1)
        lst = self.get("/api/bookmarks", self.a)
        self.assertEqual((lst["total"], lst["items"][0]["article_id"]), (1, aid))
        self.assertEqual(self.get("/api/bookmarks", self.b)["total"], 0)
        self.assertTrue(self.get(f"/api/articles/{aid}", self.a)["bookmarked"])

        self.assertEqual(self.client.delete(f"/api/bookmarks/{aid}", headers=self.h(self.a)).status_code, 200)
        self.assertEqual(self.get("/api/bookmarks", self.a)["total"], 0)
        self.assertFalse(self.get(f"/api/articles/{aid}", self.a)["bookmarked"])

    def test_missing_or_private_article(self):
        for aid in (99999999, self.text_art["article_id"]):   # không có / bài dán tay của A
            r = self.client.post("/api/bookmarks", json={"article_id": aid}, headers=self.h(self.b))
            self.assertEqual(r.status_code, 404, aid)


class TestReports(UserApiTest):
    def test_create_and_list_mine(self):
        aid = self.url_art["article_id"]
        r = self.client.post("/api/reports", json={"article_id": aid, "reason": "Tin giả",
                                                   "description": "Số liệu không khớp nguồn gốc"}, headers=self.h(self.b))
        self.assertEqual(r.status_code, 201, r.text)
        rep = r.json()
        self.assertEqual((rep["status"], rep["article"]["title"], rep["resolved_at"]), ("pending", self.url_art["article"]["title"], None))
        mine = self.get("/api/reports/mine", self.b)
        self.assertEqual([x["report_id"] for x in mine["items"]], [rep["report_id"]])
        self.assertEqual(self.get("/api/reports/mine", self.a)["total"], 0)   # A không thấy báo cáo của B

    def test_validation(self):
        aid = self.url_art["article_id"]
        for body in ({"article_id": aid, "reason": "   "}, {"article_id": aid, "reason": "x" * 256}, {"reason": "Tin giả"}):
            self.assertEqual(self.client.post("/api/reports", json=body, headers=self.h(self.a)).status_code, 422, body)
        r = self.client.post("/api/reports", json={"article_id": 99999999, "reason": "Tin giả"}, headers=self.h(self.a))
        self.assertEqual(r.status_code, 404)


class TestArticleDetail(UserApiTest):
    def test_detail_has_analysis_and_similar(self):
        d = self.get(f"/api/articles/{self.url_art['article_id']}", self.b)
        self.assertEqual(d["title"], self.url_art["article"]["title"])
        self.assertEqual((d["source"]["domain"], d["author"]["name"], d["category"]["name"]),
                         ("baomau.vn", "Tác Giả", self.url_art["category_prediction"]))
        an = d["analysis"]
        self.assertEqual((an["analysis_id"], an["trust_score"]), (self.url_art["analysis_id"], self.url_art["trust_score"]))
        self.assertEqual(an["explanations"], self.url_art["explanations"])
        self.assertEqual(len(an["criteria"]), 5)
        self.assertIsInstance(d["similar"], list)
        self.assertNotIn(self.url_art["article_id"], [s["article"]["article_id"] for s in d["similar"]])

    def test_pasted_text_is_private(self):
        aid = self.text_art["article_id"]
        self.get(f"/api/articles/{aid}", self.a)            # người phân tích xem được
        self.get(f"/api/articles/{aid}", self.b, status=404)  # người khác thì không
        self.get("/api/articles/99999999", self.a, status=404)

    def test_public_list_has_only_url_articles(self):
        r = self.client.get("/api/articles?page_size=100")   # không cần đăng nhập
        self.assertEqual(r.status_code, 200)
        ids = [x["article_id"] for x in r.json()["items"]]
        self.assertIn(self.url_art["article_id"], ids)
        self.assertNotIn(self.text_art["article_id"], ids)


class TestProfile(UserApiTest):
    def test_update_name_and_avatar(self):
        r = self.client.put("/api/auth/me", json={"full_name": "  Tên Mới ", "avatar": "https://anh.vn/a.png"},
                            headers=self.h(self.a))
        self.assertEqual(r.status_code, 200, r.text)
        u = r.json()["user"]
        self.assertEqual((u["full_name"], u["avatar"]), ("Tên Mới", "https://anh.vn/a.png"))
        self.assertNotIn("password", u)
        self.assertEqual(self.get("/api/auth/me", self.a)["user"]["full_name"], "Tên Mới")
        self.assertEqual(self.client.put("/api/auth/me", json={"full_name": " "}, headers=self.h(self.a)).status_code, 422)

    def test_change_password(self):
        email = self.a["user"]["email"]
        bad = self.client.put("/api/auth/password", json={"old_password": "sai-roi-nhe", "new_password": "matkhaumoi1"},
                              headers=self.h(self.a))
        self.assertEqual(bad.status_code, 400)   # không phải 401: không được làm frontend đăng xuất
        short = self.client.put("/api/auth/password", json={"old_password": "matkhau123", "new_password": "ngan"},
                                headers=self.h(self.a))
        self.assertEqual(short.status_code, 422)
        ok = self.client.put("/api/auth/password", json={"old_password": "matkhau123", "new_password": "matkhaumoi1"},
                             headers=self.h(self.a))
        self.assertEqual(ok.status_code, 200, ok.text)
        login = lambda pw: self.client.post("/api/auth/login", json={"email": email, "password": pw}).status_code
        self.assertEqual((login("matkhau123"), login("matkhaumoi1")), (401, 200))


class TestDashboard(UserApiTest):
    def test_counts(self):
        # Phân tích lại cùng URL: thêm lịch sử nhưng vẫn là 2 bài
        self.post_ok("/api/analyze", {"url": self.url_art["article"]["url"]}, self.a)
        self.client.post("/api/bookmarks", json={"article_id": self.url_art["article_id"]}, headers=self.h(self.a))
        d = self.get("/api/dashboard", self.a)
        self.assertEqual(d["analyzed"], 2)
        self.assertEqual(d["avg_trust_score"], round((self.url_art["trust_score"] + self.text_art["trust_score"]) / 2))
        self.assertEqual(sum(d["by_trust_level"].values()), 2)
        self.assertEqual(sum(c["count"] for c in d["by_category"]), 2)
        self.assertEqual(sum(x["count"] for x in d["daily"]), 3)
        self.assertEqual((d["bookmarks"], d["reports"]), (1, 0))
        empty = self.get("/api/dashboard", self.b)
        self.assertEqual((empty["analyzed"], empty["avg_trust_score"], empty["daily"]), (0, 0, []))


if __name__ == "__main__":
    unittest.main()
