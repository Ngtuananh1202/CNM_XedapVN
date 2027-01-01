import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";
import api from "../services/api";

export default function LoginPage() {
  const location = useLocation();
  const [form, setForm] = useState({
    email: location.state?.email || "",
    password: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [status, setStatus] = useState({ type: "idle", message: "" });
  const [linkForm, setLinkForm] = useState({
    password: "",
    showPassword: false,
  });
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

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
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

  const providerLabel =
    oauthLink?.provider === "facebook" ? "Facebook" : "Google";

  return (
    <div className="min-h-screen bg-[#f7f8f7] text-[#111827]">
      {/* Topbar */}
      <header className="border-b border-[#e5e7eb] bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
          <Link to="/login" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#1b7a3d] text-white">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-5 w-5"
              >
                <circle cx="5.5" cy="17.5" r="3.5" />
                <circle cx="18.5" cy="17.5" r="3.5" />
                <path d="M15 6a1 1 0 1 0 0-2 1 1 0 0 0 0 2zm-3 11.5V14l-3-3 4-3 2 3h2" />
              </svg>
            </span>
            <span className="text-lg font-extrabold tracking-tight text-[#111827]">
              XedapVN
            </span>
          </Link>

          <p className="text-sm text-[#4b5563]">
            Chưa có tài khoản?{" "}
            <Link
              to="/register"
              className="font-semibold text-[#111827] hover:text-[#1b7a3d] hover:underline"
            >
              Đăng ký
            </Link>
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        {/* Card 1: Đăng nhập XedapVN */}
        <section className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
          <h1 className="text-2xl font-extrabold tracking-tight text-[#111827]">
            Đăng nhập XedapVN
          </h1>

          <form onSubmit={submit} className="mt-6 space-y-4">
            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                Thư điện tử
              </span>
              <input
                type="email"
                name="email"
                value={form.email}
                onChange={updateField}
                placeholder="tuan.nguyen@gmail.com"
                className="velo-input"
                required
              />
            </label>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <span className="text-sm font-semibold text-[#111827]">
                  Mật khẩu
                </span>
                <Link
                  to="/forgot-password"
                  className="text-xs font-medium text-[#1b7a3d] underline hover:text-[#145f2f]"
                >
                  Quên mật khẩu?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  name="password"
                  value={form.password}
                  onChange={updateField}
                  placeholder="••••••••••••"
                  className="velo-input pr-14"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((visible) => !visible)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-[#6b7280] hover:text-[#111827]"
                >
                  {showPassword ? "Ẩn" : "Hiện"}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={status.type === "loading"}
              className="mt-2 w-full rounded-lg bg-[#1b7a3d] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#145f2f] disabled:opacity-50"
            >
              Đăng nhập
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-[#e5e7eb]" />
            <span className="text-xs text-[#6b7280]">
              Hoặc tiếp tục đăng nhập nhanh
            </span>
            <div className="h-px flex-1 bg-[#e5e7eb]" />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => startOAuth("google")}
              className="flex items-center justify-center gap-2 rounded-lg border border-[#d1d5db] bg-white px-4 py-2.5 text-sm font-semibold text-[#111827] transition hover:bg-[#f9fafb]"
            >
              <span className="flex h-4 w-4 items-center justify-center rounded-full border border-[#111827] text-[10px] font-bold">
                G
              </span>
              <span>Google</span>
            </button>
            <button
              type="button"
              onClick={() => startOAuth("facebook")}
              className="flex items-center justify-center gap-2 rounded-lg border border-[#d1d5db] bg-white px-4 py-2.5 text-sm font-semibold text-[#111827] transition hover:bg-[#f9fafb]"
            >
              <span className="flex h-4 w-4 items-center justify-center rounded-full bg-[#111827] text-[10px] font-bold text-white">
                f
              </span>
              <span>Facebook</span>
            </button>
          </div>

          {status.message && (
            <p
              className={`mt-4 rounded-xl px-4 py-3 text-sm font-medium ${
                status.type === "error"
                  ? "border border-[#fecaca] bg-[#fef2f2] text-[#b91c1c]"
                  : "bg-[#f3f4f6] text-[#374151]"
              }`}
            >
              {status.message}
            </p>
          )}
        </section>

        {/* Card 2: Xác nhận liên kết tài khoản OAuth (hiện khi có oauth_link=1) */}
        {oauthLink && (
          <form
            onSubmit={confirmOAuthLink}
            className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8"
          >
            <h2 className="text-lg font-extrabold text-[#111827]">
              Xác nhận liên kết tài khoản {providerLabel}
            </h2>
            <p className="mt-1 text-xs text-[#6b7280]">
              Thư điện tử{" "}
              <strong className="font-semibold text-[#111827]">
                {oauthLink.email}
              </strong>{" "}
              đã tồn tại trên XedapVN. Nhập mật khẩu hiện tại để liên kết an
              toàn với {providerLabel}.
            </p>

            <div className="mt-4 flex flex-col gap-3 sm:flex-row">
              <div className="relative flex-1">
                <input
                  type={linkForm.showPassword ? "text" : "password"}
                  value={linkForm.password}
                  onChange={(event) =>
                    setLinkForm((current) => ({
                      ...current,
                      password: event.target.value,
                    }))
                  }
                  placeholder="Nhập mật khẩu xác nhận liên kết..."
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
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-[#6b7280]"
                >
                  {linkForm.showPassword ? "Ẩn" : "Hiện"}
                </button>
              </div>

              <button
                type="submit"
                disabled={status.type === "loading"}
                className="rounded-lg bg-[#111827] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1f2937] disabled:opacity-50"
              >
                Liên kết ngay
              </button>
            </div>
          </form>
        )}

        <footer className="pb-4 text-center text-xs text-[#6b7280]">
          XedapVN — Cửa hàng xe đạp và phụ tùng · Đăng nhập nhanh và phiên bảo
          mật
        </footer>
      </main>
    </div>
  );
}
