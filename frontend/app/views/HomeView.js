/* Trang chủ: ô nhập văn bản/URL, sơ đồ quy trình 5 bước, 5 tiêu chí và Tin nổi bật trong tuần */
(function (A) {
  const { $, $$, fmt } = A.U;
  const UI = A.Views.UI;

  /* Các bước xử lý của mô hình (chỉ tên bước, không kèm số liệu) */
  const STEPS = ["Bài viết", "Tạo prompt", "Gemini API", "Kiểm tra JSON-lưu vào MYSQL", "Chủ đề + độ tin cậy"];
  const CRITERIA = ["Nguồn tin", "Tác giả", "Dẫn chứng", "Đối chiếu chéo", "Nội dung"];
  const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Các bài của tuần gần nhất: 7 ngày tính đến ngày đăng mới nhất, mới nhất đứng đầu */
  const weekOf = (articles) => {
    const sorted = articles
      .filter((a) => a.published_at)
      .sort((x, y) => String(y.published_at).localeCompare(String(x.published_at)));
    if (!sorted.length) return { list: [], from: "", to: "" };
    const to = sorted[0].published_at.slice(0, 10);
    const from = new Date(new Date(to) - 6 * 864e5).toISOString().slice(0, 10);
    return { list: sorted.filter((a) => a.published_at.slice(0, 10) >= from), from, to };
  };

  /* Chuyển động mở đầu chỉ chạy lần đầu trong mỗi phiên làm việc */
  const firstVisit = () => {
    try {
      if (sessionStorage.getItem("intro")) return false;
      sessionStorage.setItem("intro", "1");
      return true;
    } catch (e) {
      return false;
    }
  };

  /* Phần đầu: tiêu đề, ô phân tích, sơ đồ quy trình, nút gợi ý cuộn xuống */
  const hero = (intro, loggedIn) => `<section class="hero${intro ? " intro" : ""}" aria-labelledby="hh">
  <div class="ink" aria-hidden="true"></div>
  <p class="eyebrow">Công cụ kiểm chứng thông tin</p>
  <h1 id="hh">
    <span class="ln"><span>Phân tích tin tức và</span></span>
    <span class="ln"><span>bài báo bằng AI</span></span>
  </h1>
  <p class="lead">Dán nội dung hoặc đường dẫn bài báo để xem tóm tắt, từ khóa, bài viết tương tự và điểm tin cậy.</p>

  <div class="box an-box">
    <div class="tabs" id="tb" role="tablist" aria-label="Cách nhập bài">
      <button type="button" role="tab" id="t-url" aria-selected="false" aria-controls="p-url" data-action="tab" data-t="url">Nhập URL</button>
      <button type="button" class="on" role="tab" id="t-text" aria-selected="true" aria-controls="p-text" data-action="tab" data-t="text">Nhập văn bản</button>
    </div>
    <div id="p-text" role="tabpanel" aria-labelledby="t-text">
      <label class="sr" for="tx">Nội dung bài báo</label>
      <textarea id="tx" placeholder="Dán nội dung bài báo cần phân tích…" aria-describedby="ae"></textarea>
    </div>
    <div id="p-url" role="tabpanel" aria-labelledby="t-url" hidden>
      <label class="sr" for="ul">Đường dẫn bài báo</label>
      <input id="ul" type="url" inputmode="url" spellcheck="false" autocomplete="url" placeholder="https://tenbao.vn/bai-viet" aria-describedby="ae">
    </div>
    <div class="er" id="ae" role="alert"></div>
    <div class="foot">
      <span class="mut">${loggedIn ? "Kết quả được lưu vào lịch sử phân tích của bạn." : "Cần đăng nhập để phân tích bài viết."}</span>
      <button type="button" class="btn" id="an" data-action="analyze">Phân tích</button>
    </div>
  </div>

  <figure class="box flow">
    <figcaption>Quy trình phân tích</figcaption>
    <ol>${STEPS.map((s, i) => `<li><span class="n" aria-hidden="true">${i + 1}</span><span class="nm">${s}</span></li>`).join("")}</ol>
  </figure>

  <button type="button" class="cue" data-action="wk" aria-controls="tuan">
    <span>Tin nổi bật trong tuần</span>${UI.I("chev")}
  </button>
</section>`;

  /* 5 tiêu chí chấm điểm */
  const criteria = () => `<p class="crit-h">Mỗi bài viết được chấm theo 5 tiêu chí:</p>
<ol class="crit">${CRITERIA.map((c, i) => `<li><b>0${i + 1}</b><span>${c}</span></li>`).join("")}</ol>`;

  /* Tin nổi bật trong tuần: bài mới nhất làm bài chính, phần còn lại chia hai cột */
  const weekly = (articles, loggedIn) => {
    const { list, from, to } = weekOf(articles);
    const rest = list.slice(1);
    const half = Math.floor(rest.length / 2);
    const col = (items) => items.map((a) => UI.story(a)).join("");
    const news = list.length
      ? `<div class="news" id="ft">
          <div>${UI.story(list[0], true)}</div>
          <div>${col(rest.slice(0, half))}</div>
          <div>${col(rest.slice(half))}</div>
        </div>`
      : `<div class="empty" id="ft">Chưa có bài viết nào trong tuần.</div>`;
    return `<section class="weekly" id="tuan" aria-labelledby="wk-h" tabindex="-1">
  <div class="sec">
    <div>
      <h2 id="wk-h">Tin nổi bật trong tuần</h2>
      ${list.length ? `<p class="wk-range">Tuần ${fmt(from).slice(0, 5)} – ${fmt(to)}</p>` : ""}
    </div>
    <span class="mut">${loggedIn ? "Chọn một bài để xem phân tích" : "Đăng nhập để xem phân tích chi tiết"}</span>
  </div>
  ${news}
</section>`;
  };

  A.Views.Home = {
    mode: "text",

    render(articles, loggedIn) {
      this.mode = "text";
      const intro = firstVisit();
      document.body.classList.toggle("intro", intro);
      return hero(intro, loggedIn) + criteria() + weekly(articles, loggedIn);
    },

    /* Gọi sau khi gắn trang: mục Tin nổi bật hiện dần khi cuộn tới (một lần) */
    enhance() {
      const w = $("#tuan");
      if (!w || !("IntersectionObserver" in window) || reducedMotion()) return;
      w.classList.add("wait");
      const io = new IntersectionObserver(
        (entries) => {
          if (!entries.some((e) => e.isIntersecting)) return;
          w.classList.add("in");
          io.disconnect();
        },
        { threshold: 0.12 }
      );
      io.observe(w);
    },

    scrollToWeek() {
      const w = $("#tuan");
      if (!w) return;
      w.classList.add("in");
      w.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });
      w.focus({ preventScroll: true });
    },

    showTab(mode) {
      this.mode = mode;
      $$("#tb button").forEach((b) => {
        const on = b.dataset.t === mode;
        b.classList.toggle("on", on);
        b.setAttribute("aria-selected", on);
      });
      $("#p-text").hidden = mode !== "text";
      $("#p-url").hidden = mode !== "url";
      this.setError("");
    },

    read() {
      return { mode: this.mode, value: $(this.mode === "text" ? "#tx" : "#ul").value.trim() };
    },

    /* Điền lại nội dung người dùng đã nhập trước khi bị chuyển sang trang đăng nhập */
    fill(pending) {
      if (!pending) return;
      this.showTab(pending.mode);
      $(pending.mode === "text" ? "#tx" : "#ul").value = pending.value;
    },

    setError(message) {
      const e = $("#ae");
      if (e) e.textContent = message;
    },

    setBusy(busy) {
      const b = $("#an");
      if (!b) return;
      b.disabled = busy;
      b.textContent = busy ? "Đang phân tích…" : "Phân tích";
    },
  };
})(window.App);
