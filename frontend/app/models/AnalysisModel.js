/* Bảng article_analysis: kết quả phân tích của AI cho từng bài viết.
   Kết quả được backend lưu ngay khi phân tích (POST /api/analyze), frontend chỉ đọc. */
(function (A) {
  const M = (A.Models.Analysis = {
    level: (n) => (n >= 75 ? "high" : n >= 50 ? "medium" : "low"),
    /* Các thanh điểm: [tên, điểm 0-100, chữ hiển thị]. Kết quả từ backend có criteria (điểm đạt/điểm tối đa, ví dụ 22/25). */
    criteria: (n) =>
      n.criteria
        ? n.criteria.map((c) => [c.label, c.score, c.points + "/" + c.max_points])
        : [
            ["Nguồn tin", n.source_score],
            ["Tác giả", n.author_score],
            ["Dẫn chứng", n.evidence_score],
            ["Đối chiếu chéo", n.crosscheck_score],
            ["Nội dung", n.content_score],
          ].map((x) => [x[0], x[1], x[1] + "%"]),
    /* Số liệu trang tổng quan quản trị (chỉ admin) */
    stats: () => A.Api.get("/api/admin/stats"),
  });
})(window.App);
