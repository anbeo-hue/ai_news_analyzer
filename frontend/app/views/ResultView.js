/* Trang kết quả phân tích: thông tin bài viết, tóm tắt, bài tương tự, điểm tin cậy 5 tiêu chí.
   Mục "Vì sao bài viết được đánh giá như vậy?" (an.explanations) được ẩn theo yêu cầu; dữ liệu vẫn được lưu. */
(function (A) {
  const { $, esc, fmt } = A.U;
  const UI = A.Views.UI;

  /* Một dòng bài tương tự (similar_articles) */
  const similarRow = (x) => `<article class="sim-row" data-action="open" data-i="${x.article.article_id}">
      <div class="x">
        <h3><button type="button" class="card-link" data-action="open" data-i="${x.article.article_id}">${esc(x.article.title)}</button></h3>
        <span class="mut">${esc(x.article.src.name)} · ${esc(x.article.cat.name || "")}</span>
      </div>
      ${UI.bd(x.score ? x.score + "% giống" : "Cùng chuyên mục", "var(--ink-2)")}
    </article>`;

  /* Form báo cáo bài viết (ẩn cho tới khi bấm "Báo cáo bài viết") */
  const reportForm = () => `<section class="box rp" id="rpb" hidden aria-labelledby="rp-h">
  <h2 id="rp-h">Báo cáo bài viết</h2>
  <form id="f-rep" data-form="rep" novalidate>
    <label for="rp-r">Lý do</label>
    <select id="rp-r" name="r">
      <option>Thông tin sai sự thật</option>
      <option>Tin giả</option>
      <option>Nguồn không rõ ràng</option>
      <option>Nội dung xúc phạm</option>
      <option>Khác</option>
    </select>
    <label for="rp-d">Mô tả chi tiết</label>
    <textarea class="sm" id="rp-d" name="d" placeholder="Hãy nêu rõ vấn đề bạn thấy…" aria-describedby="rp-d-er"></textarea>
    <div class="er" id="rp-d-er" aria-live="polite"></div>
    <button class="btn">Gửi báo cáo</button>
  </form>
</section>`;

  A.Views.Result = {
    render({ a, similar, saved }) {
      const n = a.an;
      const [verdict, color] = UI.LV[n.trust_level];
      const keywords = String(n.keywords || "")
        .split(",")
        .map((k) => k.trim())
        .filter(Boolean);
      const criteria = A.Models.Analysis.criteria(n)
        .map(
          ([label, score, text]) => `<tr>
            <th scope="row">${esc(label)}</th>
            <td class="b"><div class="bar" aria-hidden="true"><i style="width:${score}%"></i></div></td>
            <td class="v">${esc(text)}</td>
          </tr>`
        )
        .join("");

      return `<div class="art">
<div class="art-main">
  <p class="kick">Bài viết</p>
  <h1 class="t">${esc(a.title)}</h1>
  <div class="byline">
    <span>${esc(a.src.name)}</span>
    <span>Tác giả: ${esc(a.au.name || "chưa rõ")}</span>
    <span>${fmt(a.published_at)}</span>
    <span class="lv">${UI.bd(verdict, color)}</span>
  </div>
  <dl class="facts">
    <div><dt>Chuyên mục dự đoán:</dt><dd><span class="tag strong">${esc(n.category_prediction)} · ${n.category_confidence}%</span></dd></div>
    <div><dt>Từ khóa:</dt><dd>${keywords.map((k) => `<span class="tag">${esc(k)}</span>`).join("")}</dd></div>
  </dl>
  <section class="art-sec">
    <h2>Tóm tắt nội dung</h2>
    <p class="summary">${esc(n.summary)}</p>
  </section>
  <section class="art-sec">
    <h2>Bài viết tương tự</h2>
    ${similar.map(similarRow).join("") || '<p class="empty">Chưa có bài viết tương tự.</p>'}
  </section>
  ${reportForm()}
</div>

<aside class="art-side" aria-labelledby="sc-h">
  <h2 id="sc-h">Đánh giá độ tin cậy</h2>
  <div class="big"><b>${n.trust_score}</b><small>/100</small></div>
  <p class="verdict" style="color:${color}">${verdict}</p>
  <table class="crit-t">
    <caption class="sr">Điểm theo 5 tiêu chí</caption>
    <tbody>${criteria}</tbody>
  </table>
  ${n.model_name === "mock-ai" ? '<p class="mk">Chế độ giả lập: điểm số chưa do AI thật đánh giá.</p>' : ""}
  <p class="model">Mô hình ${esc(n.model_name)} v${esc(n.model_version)} · ${fmt(n.analyzed_at)}</p>
  <div class="acts">
    <button type="button" class="btn" data-action="bm" data-i="${a.article_id}" aria-pressed="${!!saved}">${saved ? "Đã lưu · Bỏ lưu" : "Lưu bài viết"}</button>
    <button type="button" class="btn ghost" data-action="rpt" aria-controls="rpb">Báo cáo bài viết</button>
    <a class="btn ghost" href="#home">Phân tích bài khác</a>
  </div>
</aside>
</div>`;
    },

    toggleReport() {
      const box = $("#rpb");
      box.hidden = !box.hidden;
      if (box.hidden) return;
      box.scrollIntoView({ behavior: "smooth", block: "center" });
      const first = $("#rp-r");
      if (first) first.focus({ preventScroll: true });
    },

    closeReport() {
      $("#rpb").hidden = true;
    },
  };
})(window.App);
