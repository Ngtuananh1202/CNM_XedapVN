import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import api from "../services/api";

export default function LoginPage() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [showPassword, setShowPassword] = useState(false);
  const [status, setStatus] = useState({ type: "idle", message: "" });
  const [linkForm, setLinkForm] = useState({ password: "", showPassword: false });
  const [oauthLink, setOauthLink] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("oauth_link") !== "1") return null;
    return {
      provider: params.get("provider") || "google",
      email: params.get("email") || "",
    };
  });
  const { login, setOAuthSession } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    setStatus({ type: "loading", message: "Đang đăng nhập..." });
    try {
      await login(form.email.trim().toLowerCase(), form.password);
      navigate(location.state?.from || "/account", { replace: true });
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail ||
          "Đăng nhập thất bại. Vui lòng kiểm tra kết nối.",
      });
    }
  }

  function startOAuth(provider) {
    const baseUrl = api.defaults.baseURL || "http://localhost:8000/api/v1";
    window.location.assign(`${baseUrl}/auth/oauth/${provider}/login`);
  }

  async function confirmOAuthLink(event) {
    event.preventDefault();
    if (!oauthLink) return;
    setStatus({ type: "loading", message: "Đang xác nhận liên kết..." });
    try {
      const res = await api.post("/auth/oauth/link", {
        provider: oauthLink.provider,
        email: oauthLink.email,
        password: linkForm.password,
      });
      setOAuthSession(res.data.access_token, res.data.user);
      setOauthLink(null);
      navigate("/account", { replace: true });
    } catch (err) {
      setStatus({
        type: "error",
        message: err.response?.data?.detail || "Không thể liên kết tài khoản.",
      });
    }
  }

  return (
    <main className="min-h-screen bg-[#f4f3ed] px-4 py-10 text-on-surface">
      <div className="mx-auto max-w-5xl overflow-hidden rounded-[28px] border border-[#e7b51d]/30 bg-surface shadow-[0_24px_70px_rgba(31,41,55,0.12)]">
        <div className="grid md:grid-cols-[0.85fr_1.15fr]">
          <section className="relative hidden overflow-hidden bg-[#f4c430] p-10 md:block">
            <div className="absolute -left-16 -top-16 h-56 w-56 rounded-full border-[32px] border-white/20" />
            <div className="relative flex h-full flex-col justify-between">
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-full bg-[#1f2937] text-xl text-white">V</span>
                <span className="font-headline text-2xl font-black tracking-tight">VeloYellow</span>
              </div>
              <h2 className="max-w-sm font-headline text-5xl font-black leading-[1.05]">
                Chào mừng
                <br />trở lại
              </h2>
              <p className="text-sm font-medium text-[#5c4a10]">Xe đạp chất lượng • Giao hàng nhanh • Hỗ trợ tận tâm</p>
            </div>
          </section>

          <section className="p-6 sm:p-10">
            <div className="mx-auto max-w-md">
              <div className="mb-8">
                <p className="mb-2 text-sm font-bold text-[#a77b00]">TÀI KHOẢN CỦA BẠN</p>
                <h1 className="font-headline text-3xl font-black">Đăng nhập</h1>
              </div>

              <form onSubmit={submit} className="space-y-5">
                <label className="block">
                  <span className="mb-2 block text-sm font-bold">Thư điện tử</span>
                  <input
                    type="email"
                    name="email"
                    value={form.email}
                    onChange={updateField}
                    placeholder="ban@example.com"
                    className="velo-input"
                    required
                  />
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-bold">Mật khẩu</span>
                  <div className="relative">
                    <input
                      type={showPassword ? "text" : "password"}
                      name="password"
                      value={form.password}
                      onChange={updateField}
                      placeholder="Nhập mật khẩu"
                      className="velo-input pr-14"
                      required
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((visible) => !visible)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-bold text-on-surface-variant"
                    >
                      {showPassword ? "Ẩn" : "Hiện"}
                    </button>
                  </div>
                </label>

                <div className="text-right">
                  <a href="/forgot-password" className="text-sm font-bold text-[#9a7600] hover:underline">
                    Quên mật khẩu?
                  </a>
                </div>

                <button
                  type="submit"
                  disabled={status.type === "loading"}
                  className="w-full rounded-xl bg-[#f4c430] px-5 py-3.5 font-black text-[#3b3009] transition hover:bg-[#e6b91f] disabled:opacity-50"
                >
                  Đăng nhập
                </button>
              </form>

              <div className="my-6 flex items-center gap-3">
                <div className="h-px flex-1 bg-outline" />
                <span className="text-xs text-on-surface-variant">hoặc</span>
                <div className="h-px flex-1 bg-outline" />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <button type="button" onClick={() => startOAuth("google")} className="rounded-xl border border-outline px-4 py-3 text-sm font-bold hover:bg-surface-container-high">
                  Google
                </button>
                <button type="button" onClick={() => startOAuth("facebook")} className="rounded-xl border border-outline px-4 py-3 text-sm font-bold hover:bg-surface-container-high">
                  Facebook
                </button>
              </div>

              {oauthLink && (
                <form
                  onSubmit={confirmOAuthLink}
                  className="mt-6 rounded-2xl border border-[#e7b51d]/40 bg-[#fff9df] p-5"
                >
                  <p className="text-sm font-black">Xác nhận liên kết tài khoản</p>
                  <p className="mt-1 text-xs text-on-surface-variant">
                    Email <strong>{oauthLink.email}</strong> đã được sử dụng bởi tài khoản thường.
                    Nhập mật khẩu để liên kết với {oauthLink.provider === "google" ? "Google" : "Facebook"}.
                  </p>
                  <label className="mt-4 block">
                    <span className="mb-2 block text-sm font-bold">Mật khẩu tài khoản</span>
                    <div className="relative">
                      <input
                        type={linkForm.showPassword ? "text" : "password"}
                        value={linkForm.password}
                        onChange={(event) =>
                          setLinkForm((current) => ({
                            ...current,
                            password: event.target.value,
                          }))
                        }
                        placeholder="Nhập mật khẩu hiện tại"
                        className="velo-input pr-14"
                        required
                      />
                      <button
                        type="button"
                        onClick={() =>
                          setLinkForm((current) => ({
                            ...current,
                            showPassword: !current.showPassword,
                          }))
                        }
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-bold"
                      >
                        {linkForm.showPassword ? "Ẩn" : "Hiện"}
                      </button>
                    </div>
                  </label>
                  <button
                    type="submit"
                    disabled={status.type === "loading"}
                    className="mt-4 w-full rounded-xl bg-[#f4c430] px-4 py-3 text-sm font-black text-[#3b3009] disabled:opacity-50"
                  >
                    Liên kết ngay
                  </button>
                </form>
              )}

              {status.message && (
                <p className={`mt-5 rounded-xl px-4 py-3 text-sm font-bold ${status.type === "error" ? "bg-error-container text-on-error-container" : "bg-surface-container-high text-on-surface"}`}>
                  {status.message}
                </p>
              )}

              <p className="mt-6 text-center text-sm">
                Chưa có tài khoản?{" "}
                <Link to="/register" className="font-bold text-[#9a7600] hover:underline">Đăng ký</Link>
              </p>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
