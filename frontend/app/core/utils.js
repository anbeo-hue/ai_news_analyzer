(function (A) {
  const DATE = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });
  A.U = {
    $: (s) => document.querySelector(s),
    $$: (s) => [...document.querySelectorAll(s)],
    esc: (s) =>
      String(s ?? "").replace(
        /[&<>"]/g,
        (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]
      ),
    today: () => new Date().toISOString().slice(0, 10),
    /* Ngày YYYY-MM-DD -> dd/mm/yyyy theo định dạng tiếng Việt (Intl), "—" nếu trống */
    fmt: (s) => {
      if (!s) return "—";
      const [y, m, d] = String(s).slice(0, 10).split("-").map(Number);
      return DATE.format(new Date(y, m - 1, d));
    },
    avg: (l) => (l.length ? Math.round(l.reduce((a, b) => a + b, 0) / l.length) : 0),
  };
})(window.App);
