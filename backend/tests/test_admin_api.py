"""Nhóm B: /api/admin/*. Chạy trên database riêng ai_news_analyzer_test."""
import unittest
from unittest import mock

from test_api import ApiTest, query, setUpModule  # noqa: F401  (setUpModule: dựng lại database test)

from app import db
from app.services import fetcher, storage
from test_api import SETTINGS

ADMIN_ENDPOINTS = [
    ("get", "/api/admin/users"), ("put", "/api/admin/users/1"), ("delete", "/api/admin/users/1"),
    ("get", "/api/admin/sources"), ("post", "/api/admin/sources"), ("put", "/api/admin/sources/1"),
    ("delete", "/api/admin/sources/1"),
    ("get", "/api/admin/categories"), ("post", "/api/admin/categories"), ("put", "/api/admin/categories/1"),
    ("get", "/api/admin/articles"), ("delete", "/api/admin/articles/1"),
    ("get", "/api/admin/reports"), ("put", "/api/admin/reports/1"),
    ("get", "/api/admin/stats"),
]


class AdminTest(ApiTest):
    n = 0

    def setUp(self):
        super().setUp()
        AdminTest.n += 1
        self.user = self.register(f"thuong{self.n}@test.vn")
        self.admin = self.register(f"quantri{self.n}@test.vn")
        query("UPDATE users SET role = 'admin' WHERE user_id = %s", (self.admin["user"]["user_id"],))

    def call(self, method, path, who=None, body=None, status=200):
        kw = {"headers": self.bearer((who or self.admin)["token"])}
        if body is not None:
            kw["json"] = body
        r = getattr(self.client, method)(path, **kw)
        self.assertEqual(r.status_code, status, f"{method} {path}: {r.text}")
        return r.json()

    def analyze_url(self, url, domain, who=None):
        art = fetcher.FetchedArticle(url=url, domain=domain, title="Bài " + url, text="Nội dung kinh tế thuế " * 30,
                                     author="", published_at="")
        with mock.patch.object(fetcher, "fetch_article", return_value=art):
            return self.call("post", "/api/analyze", who or self.user, {"url": url})


class TestPermissions(AdminTest):
    def test_normal_user_gets_403_everywhere(self):
        for method, path in ADMIN_ENDPOINTS:
            body = {} if method in ("post", "put") else None
            self.call(method, path, self.user, body, status=403)

    def test_no_token_gets_401(self):
        for method, path in ADMIN_ENDPOINTS:
            self.assertEqual(getattr(self.client, method)(path).status_code, 401, path)

    def test_role_comes_from_database_not_token(self):
        self.call("get", "/api/admin/stats", self.admin)
        query("UPDATE users SET role = 'user' WHERE user_id = %s", (self.admin["user"]["user_id"],))
        self.call("get", "/api/admin/stats", self.admin, status=403)   # cùng token, quyền đã bị hạ


class TestAdminUsers(AdminTest):
    def test_search(self):
        found = self.call("get", f"/api/admin/users?q=thuong{self.n}@")
        self.assertEqual([u["email"] for u in found["items"]], [f"thuong{self.n}@test.vn"])
        self.assertNotIn("password", found["items"][0])
        self.assertIn("analysis_count", found["items"][0])
        self.assertEqual(self.call("get", "/api/admin/users?q=%25")["total"], 0)   # gõ "%" không khớp tất cả
        self.assertEqual(self.call("get", "/api/admin/users?page_size=1")["page_size"], 1)

    def test_block_unblock_and_role(self):
        uid = self.user["user"]["user_id"]
        self.assertEqual(self.call("put", f"/api/admin/users/{uid}", body={"status": "blocked"})["user"]["status"], "blocked")
        self.call("get", "/api/auth/me", self.user, status=401)
        self.call("put", f"/api/admin/users/{uid}", body={"status": "active"})
        self.call("get", "/api/auth/me", self.user)
        self.call("put", f"/api/admin/users/{uid}", body={"role": "admin"})
        self.call("get", "/api/admin/stats", self.user)   # đã lên admin
        self.call("put", f"/api/admin/users/{uid}", body={"status": "khoa"}, status=422)
        self.call("put", f"/api/admin/users/{uid}", body={}, status=400)
        self.call("put", "/api/admin/users/99999999", body={"status": "active"}, status=404)

    def test_cannot_lock_demote_or_delete_self(self):
        me = self.admin["user"]["user_id"]
        self.call("put", f"/api/admin/users/{me}", body={"status": "blocked"}, status=400)
        self.call("put", f"/api/admin/users/{me}", body={"role": "user"}, status=400)
        self.call("delete", f"/api/admin/users/{me}", status=400)
        self.assertEqual(query("SELECT role, status FROM users WHERE user_id = %s", (me,))[0],
                         {"role": "admin", "status": "active"})

    def test_delete_user(self):
        uid = self.user["user"]["user_id"]
        self.call("delete", f"/api/admin/users/{uid}")
        self.call("delete", f"/api/admin/users/{uid}", status=404)


class TestAdminSources(AdminTest):
    def test_crud_and_score_used_by_analyze(self):
        s = self.call("post", "/api/admin/sources", body={"name": "Báo Mới", "domain": f"https://www.Moi{self.n}.vn/abc",
                                                          "reliability_score": 70}, status=201)
        self.assertEqual((s["domain"], s["url"], s["reliability_score"]), (f"moi{self.n}.vn", f"https://moi{self.n}.vn", 70.0))
        self.call("post", "/api/admin/sources", body={"name": "Trùng", "domain": f"moi{self.n}.vn"}, status=409)
        for bad in ({"reliability_score": 101}, {"reliability_score": -1}, {"domain": "khongcodaucham"}, {"name": " "}):
            self.call("put", f"/api/admin/sources/{s['source_id']}", body=bad, status=422)

        upd = self.call("put", f"/api/admin/sources/{s['source_id']}", body={"reliability_score": 77, "status": "inactive"})
        self.assertEqual((upd["reliability_score"], upd["status"]), (77.0, "inactive"))
        res = self.analyze_url(f"https://moi{self.n}.vn/bai-1", f"moi{self.n}.vn")
        self.assertEqual(res["source_score"], 77)   # /api/analyze đọc điểm admin vừa sửa

        self.call("delete", f"/api/admin/sources/{s['source_id']}", status=409)   # đang có bài viết
        self.assertEqual(self.call("get", "/api/admin/sources?page_size=100")["total"],
                         query("SELECT COUNT(*) n FROM sources")[0]["n"])

    def test_delete_unused_and_missing(self):
        s = self.call("post", "/api/admin/sources", body={"name": "Xóa", "domain": f"xoa{self.n}.vn"}, status=201)
        self.assertEqual(s["reliability_score"], 50.0)
        self.call("delete", f"/api/admin/sources/{s['source_id']}")
        self.call("delete", f"/api/admin/sources/{s['source_id']}", status=404)
        self.call("put", "/api/admin/sources/99999999", body={"name": "X"}, status=404)

    def test_rename_to_existing_domain(self):
        self.call("post", "/api/admin/sources", body={"name": "A", "domain": f"a{self.n}.vn"}, status=201)
        b = self.call("post", "/api/admin/sources", body={"name": "B", "domain": f"b{self.n}.vn"}, status=201)
        self.call("put", f"/api/admin/sources/{b['source_id']}", body={"domain": f"a{self.n}.vn"}, status=409)


class TestAdminCategories(AdminTest):
    def test_create_update_toggle_no_delete(self):
        c = self.call("post", "/api/admin/categories", body={"name": f"Văn hóa {self.n}", "description": "VH"}, status=201)
        self.assertEqual((c["status"], c["article_count"]), ("active", 0))
        self.call("post", "/api/admin/categories", body={"name": f"Văn hóa {self.n}"}, status=409)
        self.call("post", "/api/admin/categories", body={"name": "  "}, status=422)
        off = self.call("put", f"/api/admin/categories/{c['category_id']}", body={"status": "inactive", "description": "Mới"})
        self.assertEqual((off["status"], off["description"]), ("inactive", "Mới"))
        with db.connection(SETTINGS) as conn:
            self.assertNotIn(c["name"], storage.active_categories(conn))   # AI không được chọn chuyên mục đã tắt
        self.call("put", f"/api/admin/categories/{c['category_id']}", body={"status": "deleted"}, status=422)
        self.call("delete", f"/api/admin/categories/{c['category_id']}", status=405)   # không có xóa cứng
        names = [x["name"] for x in self.call("get", "/api/admin/categories?page_size=100")["items"]]
        self.assertIn(c["name"], names)


class TestAdminArticlesReports(AdminTest):
    def test_filter_and_delete_article(self):
        res = self.analyze_url(f"https://loc{self.n}.vn/bai", f"loc{self.n}.vn")
        aid, level = res["article_id"], res["trust_level"]
        cat_id = query("SELECT category_id FROM articles WHERE article_id = %s", (aid,))[0]["category_id"]
        ids = lambda qs: [a["article_id"] for a in self.call("get", "/api/admin/articles?page_size=100&" + qs)["items"]]
        self.assertIn(aid, ids(f"trust_level={level}&category_id={cat_id}"))
        other = next(x for x in ("high", "medium", "low") if x != level)
        self.assertNotIn(aid, ids(f"trust_level={other}"))
        self.assertIn(aid, ids(f"q=loc{self.n}"))
        self.call("get", "/api/admin/articles?trust_level=rat-cao", status=422)

        self.call("delete", f"/api/admin/articles/{aid}")
        self.assertEqual(query("SELECT COUNT(*) n FROM analysis_history WHERE article_id = %s", (aid,))[0]["n"], 0)
        self.call("delete", f"/api/admin/articles/{aid}", status=404)

    def test_reports_flow(self):
        aid = self.analyze_url(f"https://bc{self.n}.vn/bai", f"bc{self.n}.vn")["article_id"]
        rep = self.call("post", "/api/reports", self.user, {"article_id": aid, "reason": "Tin giả"}, status=201)
        rid = rep["report_id"]
        pending = self.call("get", "/api/admin/reports?status=pending&page_size=100")
        mine = next(r for r in pending["items"] if r["report_id"] == rid)
        self.assertEqual(mine["user"]["email"], self.user["user"]["email"])
        self.call("get", "/api/admin/reports?status=xyz", status=422)

        done = self.call("put", f"/api/admin/reports/{rid}", body={"status": "resolved", "admin_note": "Đã gỡ bài"})
        self.assertEqual((done["status"], done["admin_note"]), ("resolved", "Đã gỡ bài"))
        self.assertIsNotNone(done["resolved_at"])
        self.assertNotIn(rid, [r["report_id"] for r in self.call("get", "/api/admin/reports?status=pending&page_size=100")["items"]])
        self.assertIsNotNone(self.call("put", f"/api/admin/reports/{rid}", body={"status": "rejected"})["resolved_at"])
        self.assertIsNone(self.call("put", f"/api/admin/reports/{rid}", body={"status": "reviewing"})["resolved_at"])
        self.call("put", "/api/admin/reports/99999999", body={"status": "resolved"}, status=404)
        # người gửi thấy phản hồi của admin
        self.assertEqual(self.call("get", "/api/reports/mine", self.user)["items"][0]["status"], "reviewing")

    def test_stats(self):
        self.analyze_url(f"https://tk{self.n}.vn/bai", f"tk{self.n}.vn")
        s = self.call("get", "/api/admin/stats")
        counts = query("""SELECT (SELECT COUNT(*) FROM articles) articles, (SELECT COUNT(*) FROM analysis_history) analyses,
                                 (SELECT COUNT(*) FROM users WHERE role='user') users""")[0]
        self.assertEqual((s["articles"], s["analyses"], s["users"]), (counts["articles"], counts["analyses"], counts["users"]))
        self.assertGreaterEqual(sum(x["count"] for x in s["daily"]), 1)
        self.assertEqual(sum(s["by_trust_level"].values()),
                         query("SELECT COUNT(DISTINCT article_id) n FROM article_analysis")[0]["n"])
        self.assertLessEqual(len(s["recent_reports"]), 4)


if __name__ == "__main__":
    unittest.main()
