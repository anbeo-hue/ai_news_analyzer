/* Điều khiển phần khung: header/menu, footer, menu xổ xuống, nút mở menu trên điện thoại */
(function (A) {
  const V = () => A.Views.Layout;
  let started = false; /* lần hiển thị đầu tiên không chuyển focus */
  A.Controllers.Layout = {
    init() {
      A.Events.register({
        actions: {
          dd: (el) => V().toggleMenu(el),
          burger: () => V().toggleNav(),
          skip: () => V().focusMain(),
        },
      });
      document.addEventListener("click", (e) => V().closeMenus(e.target.closest('[data-action="dd"]')));
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") V().closeMenus();
      });
      V().footer();
    },
    render() {
      V().header(A.Session.user);
    },
    /* Mỗi lần đổi trang: đánh dấu mục menu, đóng menu, đổi tiêu đề tab, đưa focus về vùng nội dung */
    syncNav(h) {
      V().setActive(h);
      V().closeNav();
      V().setTitle(h);
      if (started) V().focusMain();
      started = true;
    },
  };
})(window.App);
