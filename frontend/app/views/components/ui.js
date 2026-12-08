/* Thành phần giao diện dùng chung: huy hiệu, thẻ số liệu, bảng, biểu đồ, thẻ bài viết.
   Mọi hàm chỉ trả về chuỗi HTML; dữ liệu do người dùng nhập luôn được esc() trước khi chèn. */
(function (A) {
  const { esc, fmt } = A.U;

  /* Mức độ tin cậy (article_analysis.trust_level) và trạng thái báo cáo (reports.status) */
  const LV = {
    high: ["Đáng tin cậy", "var(--ok)"],
    medium: ["Cần kiểm chứng", "var(--warn)"],
    low: ["Độ tin cậy thấp", "var(--bad)"],
  };
  const RS = {
    pending: ["Chờ xử lý", "var(--warn)"],
    resolved: ["Đã xử lý", "var(--ok)"],
    rejected: ["Đã từ chối", "var(--bad)"],
  };

  /* Icon SVG (xem icons.js) */
  const I = (n, c = "") =>
    `<svg class="ic ${c}" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-${n}"/></svg>`;

  /* Huy hiệu: ô vuông màu + chữ cùng màu */
  const bd = (text, color) => `<span class="bg" style="--c:${color}"><i></i>${text}</span>`;

  /* Tiêu đề bài viết dạng nút: bấm/Enter đều mở trang kết quả */
  const titleBtn = (a) =>
    `<button type="button" class="card-link" data-action="open" data-i="${a.article_id}">${esc(a.title)}</button>`;

  const UI = (A.Views.UI = {
    LV,
    RS,
    I,
    bd,

    /* Huy hiệu điểm tin cậy, màu theo mức */
    sc: (n) => bd(n, LV[A.Models.Analysis.level(n)][1]),

    /* Nút nhỏ trong bảng; label (tùy chọn) là tên đầy đủ cho trình đọc màn hình, ví dụ "Xóa: <tiêu đề>" */
    bt: (action, id, text, cls = "ghost", label) =>
      `<button type="button" class="btn ${cls} sm" data-action="${action}" data-i="${id}"` +
      (label ? ` aria-label="${esc(label)}"` : "") +
      `>${text}</button>`,

    /* Thẻ số liệu: icon, nhãn, giá trị, ghi chú (tùy chọn) */
    st: (icon, label, value, note) => `<div class="st">
        ${I(icon)}
        <span class="l">${label}</span>
        <b>${value}</b>
        ${note ? `<small>${note}</small>` : ""}
      </div>`,

    /* Dòng bài viết trong danh sách (phân tích gần đây…): cả dòng bấm được */
    row: (a, meta, right) => `<article class="hi" data-action="open" data-i="${a.article_id}">
        <div class="x">
          <h3>${titleBtn(a)}</h3>
          <span class="mut">${meta}</span>
        </div>
        ${right || ""}
      </article>`,

    /* Ô bảng một dòng, chữ dài bị cắt và hiện đầy đủ khi rê chuột */
    td: (s) => `<td class="tt" title="${esc(s)}">${esc(s)}</td>`,

    /* Bảng: h là danh sách tiêu đề cột ("" = cột thao tác), r là các <tr> đã dựng sẵn */
    tbl(h, r) {
      if (!r.length) return `<div class="empty">Không có dữ liệu phù hợp.</div>`;
      const head = h.map((x) => `<th scope="col">${x || '<span class="sr">Thao tác</span>'}</th>`).join("");
      return `<div class="tw"><table>
        <thead><tr>${head}</tr></thead>
        <tbody>${r.join("")}</tbody>
      </table></div>`;
    },

    /* Biểu đồ cột 7 ngày gần nhất từ danh sách ngày YYYY-MM-DD.
       Ngày không có lượt nào chỉ hiện số 0 trên đường đáy, không vẽ cột giả. */
    bars(dates) {
      const end = dates.length ? new Date(Math.max(...dates.map((x) => +new Date(x)))) : new Date();
      const days = [...Array(7)].map((_, i) => {
        const k = new Date(end - (6 - i) * 864e5).toISOString().slice(0, 10);
        return [k.slice(8) + "/" + k.slice(5, 7), dates.filter((x) => x === k).length];
      });
      const max = Math.max(1, ...days.map((x) => x[1]));
      const label = days.map(([d, n]) => `${d}: ${n} lượt`).join(", ");
      const cols = days
        .map(
          ([d, n]) => `<div>
            <u><i class="${n ? "" : "z"}" style="height:${(n / max) * 100}%"><em>${n}</em></i></u>
            <span>${d}</span>
          </div>`
        )
        .join("");
      return `<div class="bc" role="img" aria-label="${label}">${cols}</div>`;
    },

    /* Biểu đồ vòng phân bố độ tin cậy từ danh sách trust_level */
    donut(levels) {
      const total = levels.length;
      const high = levels.filter((x) => x === "high").length;
      const medium = levels.filter((x) => x === "medium").length;
      const low = total - high - medium;
      const a = Math.round((high / (total || 1)) * 100);
      const b = a + Math.round((medium / (total || 1)) * 100);
      const legend = (c, n, v) => `<span><span><i style="--c:${c}"></i>${n}</span>${v}</span>`;
      const label = `${total} bài: ${LV.high[0]} ${high}, ${LV.medium[0]} ${medium}, ${LV.low[0]} ${low}`;
      return `<div class="dn" role="img" aria-label="${label}" style="--a:${a};--b:${b}${total ? "" : ";background:var(--soft)"}">
          <b><span>${total}<small>bài</small></span></b>
        </div>
        <div class="lg" aria-hidden="true">
          ${legend(LV.high[1], LV.high[0], high)}
          ${legend(LV.medium[1], LV.medium[0], medium)}
          ${legend(LV.low[1], LV.low[0], low)}
        </div>`;
    },

    /* Thẻ bài viết (trang Đã lưu): cả thẻ bấm được; extra là phần chân thẻ (nút) */
    card: (a, extra) => `<article class="card" data-action="open" data-i="${a.article_id}">
        <div class="row"><span class="cat">${esc(a.cat.name || "Khác")}</span>${UI.sc(a.an.trust_score)}</div>
        <h2>${titleBtn(a)}</h2>
        ${a.an.summary ? `<p class="sum">${esc(a.an.summary)}</p>` : ""}
        <div class="mut by">${esc(a.src.name)} · ${fmt(a.published_at)}</div>
        ${extra ? `<div class="card-ft">${extra}</div>` : ""}
      </article>`,

    /* Bài trong mục Tin nổi bật (kiểu trang báo); bài chính hiện thêm tóm tắt */
    story: (
      a,
      lead
    ) => `<article class="story${lead ? " lead-story" : ""}" data-action="open" data-i="${a.article_id}">
        <div class="top"><span class="cat">${esc(a.cat.name || "Khác")}</span>${UI.sc(a.an.trust_score)}</div>
        <h3>${titleBtn(a)}</h3>
        ${lead && a.an.summary ? `<p>${esc(a.an.summary)}</p>` : ""}
        <span class="by">${esc(a.src.name)} · ${fmt(a.published_at)}</span>
      </article>`,

    /* Phân trang dưới danh sách. d = {total, page, page_size} từ API; base = route, ví dụ "history".
       Mỗi nút là liên kết #history?page=N nên tải lại trang hoặc bấm Back vẫn đúng trang.
       Nhiều trang thì rút gọn: 1 … 4 5 6 … 12. Chỉ có 1 trang thì không hiện gì. */
    pager(d, base) {
      const n = Math.ceil(d.total / d.page_size),
        p = d.page;
      if (n <= 1) return "";
      const num = (k) => k.toLocaleString("vi-VN");
      const href = (k) => `#${base}${k > 1 ? "?page=" + k : ""}`;
      const page = (k) =>
        k === p
          ? `<li><a href="${href(k)}" aria-current="page" aria-label="Trang ${num(k)}, trang đang xem">${num(k)}</a></li>`
          : `<li><a href="${href(k)}" aria-label="Trang ${num(k)}">${num(k)}</a></li>`;
      /* Trước/Sau: ở trang đầu/cuối thì là liên kết không có href (không bấm, không nhận Tab) */
      const step = (k, text, label, cls) =>
        `<li><a class="pg-step ${cls}"${k >= 1 && k <= n ? ` href="${href(k)}"` : ' aria-disabled="true"'} aria-label="${label}">` +
        (cls === "prev" ? I("chev") + `<span class="pg-t">${text}</span>` : `<span class="pg-t">${text}</span>` + I("chev")) +
        `</a></li>`;
      /* Trang đầu, trang cuối và hai trang kề trang đang xem; khoảng trống đúng 1 trang thì hiện luôn số đó */
      const keep = [...new Set([1, p - 1, p, p + 1, n])].filter((k) => k >= 1 && k <= n).sort((a, b) => a - b);
      let items = "",
        last = 0;
      for (const k of keep) {
        if (k - last === 2) items += page(k - 1);
        else if (k - last > 2) items += `<li class="pg-gap" aria-hidden="true">…</li>`;
        items += page(k);
        last = k;
      }
      const from = (p - 1) * d.page_size + 1,
        to = Math.min(d.total, p * d.page_size);
      return `<nav class="pg" aria-label="Phân trang">
        <p class="pg-info">Hiển thị ${num(from)}–${num(to)} trên ${num(d.total)}</p>
        <ul>${step(p - 1, "Trước", "Trang trước", "prev")}${items}${step(p + 1, "Sau", "Trang sau", "next")}</ul>
      </nav>`;
    },

    /* Nút xóa cần bấm hai lần: lần đầu chỉ "lên đạn", trả về true ở lần bấm thứ hai trong 3 giây */
    armed(el) {
      if (el.dataset.sure) return true;
      el.dataset.sure = 1;
      const text = el.textContent;
      const label = el.getAttribute("aria-label");
      el.textContent = "Bấm lại để xác nhận";
      if (label) el.setAttribute("aria-label", "Bấm lại để xác nhận: " + label);
      setTimeout(() => {
        el.textContent = text;
        if (label) el.setAttribute("aria-label", label);
        delete el.dataset.sure;
      }, 3000);
      return false;
    },
  });
})(window.App);
