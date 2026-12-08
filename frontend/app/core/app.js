/* AI News – ứng dụng MVC thuần HTML/CSS/JavaScript, không cần build.
   Mọi module nằm trong vùng tên window.App:
   App.Api · App.Models · App.Views · App.Controllers · App.DB · App.Router · App.Events · App.Session · App.Validator · App.U */
window.App = {
  config: {
    name: "AI News",
    version: "1.0.0",
    apiBase: "http://localhost:8001",
    /* Quên mật khẩu hiện chỉ là giả lập (chưa gửi email, mật khẩu thật không đổi) nên tắt.
       Làm thật xong thì đổi thành true để hiện lại liên kết và trang #forgot. */
    forgotPassword: false,
  },
  Models: {},
  Views: {},
  Controllers: {},
};
