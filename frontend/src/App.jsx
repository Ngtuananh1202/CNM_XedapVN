import { useEffect, useMemo, useRef, useState } from "react";
import {
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import api from "./services/api";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import useAuth from "./hooks/useAuth";

function OAuthTokenSync() {
  const location = useLocation();
  const navigate = useNavigate();
  const { setOAuthSession, logout } = useAuth();
  const processedTokenRef = useRef(null);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const oauthToken = params.get("oauth_token");
    if (!oauthToken || processedTokenRef.current === oauthToken) return;
    processedTokenRef.current = oauthToken;

    // Xóa sạch phiên cũ ngay lập tức để tránh hiển thị nhầm tài khoản trước đó
    localStorage.removeItem("veloyellow_auth");
    delete api.defaults.headers.common.Authorization;

    api
      .get("/auth/me", {
        headers: { Authorization: `Bearer ${oauthToken}` },
      })
      .then((res) => {
        setOAuthSession(oauthToken, res.data);
        navigate(location.pathname || "/account", { replace: true });
      })
      .catch(async () => {
        processedTokenRef.current = null;
        if (typeof logout === "function") await logout();
        navigate("/login", { replace: true });
      });
  }, [location.pathname, location.search, logout, navigate, setOAuthSession]);

  return null;
}

export function RegisterPage() {
  const [form, setForm] = useState({ fullName: "", email: "", password: "" });
  const [pendingRegistration, setPendingRegistration] = useState(null);
  const [submittedEmail, setSubmittedEmail] = useState("");
  const [status, setStatus] = useState({ type: "idle", message: "" });
  const [expiresAt, setExpiresAt] = useState(null);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [showPassword, setShowPassword] = useState(false);
  const [isVerified, setIsVerified] = useState(false);
  const verifiedTokenRef = useRef("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("verify_token");
    if (!token || verifiedTokenRef.current === token) return;
    verifiedTokenRef.current = token;

    setStatus({
      type: "loading",
      message: "Đang xác minh và tạo tài khoản...",
    });

    api
      .get("/auth/verify-email", { params: { token }, timeout: 15000 })
      .then((res) => {
        setIsVerified(true);
        setSubmittedEmail(res.data?.email || "Tài khoản mới");
        setPendingRegistration(null);
        setExpiresAt(null);
        setSecondsLeft(0);
        setStatus({
          type: "success",
          message:
            res.data?.message || "Xác minh thành công. Tài khoản đã được tạo.",
        });
        window.history.replaceState({}, "", window.location.pathname);
      })
      .catch((err) => {
        setIsVerified(false);
        const detail = err.response?.data?.detail;
        const msg =
          detail ||
          (err.code === "ECONNABORTED"
            ? "Xác minh quá thời gian chờ (timeout). Vui lòng thử lại."
            : err.response?.status
              ? `Không thể xác minh tài khoản (HTTP ${err.response.status}).`
              : "Không thể kết nối tới máy chủ để xác minh tài khoản.");
        setStatus({ type: "error", message: msg });
        window.history.replaceState({}, "", window.location.pathname);
      });
  }, []);

  useEffect(() => {
    if (!expiresAt) return undefined;
    const timer = window.setInterval(() => {
      const remaining = Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));
      setSecondsLeft(remaining);
      if (remaining === 0) window.clearInterval(timer);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [expiresAt]);

  const passwordChecks = useMemo(
    () => ({
      length: form.password.length >= 8,
      uppercase: /[A-Z]/.test(form.password),
      number: /[0-9]/.test(form.password),
    }),
    [form.password],
  );

  const emailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email);
  const passwordValid =
    passwordChecks.length && passwordChecks.uppercase && passwordChecks.number;
  const formValid =
    form.fullName.trim().length >= 2 && emailValid && passwordValid;

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  async function register(event) {
    event.preventDefault();
    if (!formValid) {
      setStatus({
        type: "error",
        message: "Vui lòng kiểm tra lại các thông tin bắt buộc.",
      });
      return;
    }

    const payload = {
      full_name: form.fullName.trim(),
      email: form.email.trim().toLowerCase(),
      password: form.password,
    };

    setStatus({ type: "loading", message: "Đang gửi thư xác minh..." });
    try {
      const res = await api.post("/auth/register", payload);
      setIsVerified(false);
      setPendingRegistration(payload);
      setSubmittedEmail(res.data.email);
      setExpiresAt(Date.now() + 15 * 60 * 1000);
      setSecondsLeft(15 * 60);
      setStatus({ type: "success", message: res.data.message });
      setForm({ fullName: "", email: "", password: "" });
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail || "Đăng ký thất bại. Vui lòng thử lại.",
      });
    }
  }

  async function resendVerification() {
    if (!pendingRegistration) return;
    setStatus({ type: "loading", message: "Đang gửi lại thư xác minh..." });
    try {
      const res = await api.post(
        "/auth/resend-verification",
        pendingRegistration,
      );
      setExpiresAt(Date.now() + 15 * 60 * 1000);
      setSecondsLeft(15 * 60);
      setStatus({ type: "success", message: res.data.message });
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail || "Không thể gửi lại thư xác minh.",
      });
    }
  }

  const countdown = `${String(Math.floor(secondsLeft / 60)).padStart(2, "0")}:${String(secondsLeft % 60).padStart(2, "0")}`;

  return (
    <main className="min-h-screen bg-[#f4f3ed] px-4 py-10 text-on-surface">
      <div className="mx-auto max-w-5xl overflow-hidden rounded-[28px] border border-[#e7b51d]/30 bg-surface shadow-[0_24px_70px_rgba(31,41,55,0.12)]">
        <div className="grid md:grid-cols-[0.85fr_1.15fr]">
          <section className="relative hidden overflow-hidden bg-[#f4c430] p-10 md:block">
            <div className="absolute -left-16 -top-16 h-56 w-56 rounded-full border-[32px] border-white/20" />
            <div className="relative flex h-full flex-col justify-between">
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-full bg-[#1f2937] text-xl text-white">
                  V
                </span>
                <span className="font-headline text-2xl font-black tracking-tight">
                  VeloYellow
                </span>
              </div>
              <div>
                <p className="mb-3 text-sm font-bold uppercase tracking-[0.24em] text-[#5c4a10]">
                  Bắt đầu hành trình
                </p>
                <h2 className="max-w-sm font-headline text-5xl font-black leading-[1.05]">
                  Tạo tài khoản
                  <br />
                  cùng VeloYellow
                </h2>
              </div>
              <p className="text-sm font-medium text-[#5c4a10]">
                Xe đạp chất lượng • Giao hàng nhanh • Hỗ trợ tận tâm
              </p>
            </div>
          </section>

          <section className="p-6 sm:p-10">
            <div className="mx-auto max-w-md">
              <div className="mb-8">
                <p className="mb-2 text-sm font-bold text-[#a77b00]">
                  TÀI KHOẢN MỚI
                </p>
                <h1 className="font-headline text-3xl font-black">
                  Đăng ký tài khoản
                </h1>
              </div>

              <form onSubmit={register} className="space-y-5">
                <label className="block">
                  <span className="mb-2 block text-sm font-bold">Họ tên</span>
                  <input
                    name="fullName"
                    value={form.fullName}
                    onChange={updateField}
                    placeholder="Nguyễn Văn An"
                    className="velo-input"
                  />
                  {form.fullName && form.fullName.trim().length < 2 && (
                    <span className="mt-1 block text-xs text-error">
                      Họ tên cần ít nhất 2 ký tự
                    </span>
                  )}
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-bold">
                    Thư điện tử
                  </span>
                  <input
                    type="email"
                    name="email"
                    value={form.email}
                    onChange={updateField}
                    placeholder="ban@example.com"
                    className="velo-input"
                  />
                  {form.email && !emailValid && (
                    <span className="mt-1 block text-xs text-error">
                      Địa chỉ email chưa hợp lệ
                    </span>
                  )}
                </label>

                <label className="block">
                  <span className="mb-2 block text-sm font-bold">Mật khẩu</span>
                  <div className="relative">
                    <input
                      type={showPassword ? "text" : "password"}
                      name="password"
                      value={form.password}
                      onChange={updateField}
                      placeholder="Tối thiểu 8 ký tự"
                      className="velo-input pr-14"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((visible) => !visible)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-bold text-on-surface-variant"
                    >
                      {showPassword ? "Ẩn" : "Hiện"}
                    </button>
                  </div>
                  <div className="mt-2 grid grid-cols-3 gap-2 text-xs">
                    {[
                      [passwordChecks.length, "8+ ký tự"],
                      [passwordChecks.uppercase, "Chữ hoa"],
                      [passwordChecks.number, "Có số"],
                    ].map(([valid, label]) => (
                      <span
                        key={label}
                        className={
                          valid
                            ? "text-success font-bold"
                            : "text-on-surface-variant"
                        }
                      >
                        {valid ? "✓" : "○"} {label}
                      </span>
                    ))}
                  </div>
                </label>

                <button
                  type="submit"
                  disabled={!formValid || status.type === "loading"}
                  className="w-full rounded-xl bg-[#f4c430] px-5 py-3.5 font-black text-[#3b3009] transition hover:bg-[#e6b91f] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Tạo tài khoản
                </button>
              </form>

              {submittedEmail && (
                <div className="mt-6 rounded-2xl border border-[#e7b51d]/40 bg-[#fff9df] p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-sm font-black">
                        Trạng thái xác minh tài khoản
                      </p>
                      <p className="mt-1 text-xs text-on-surface-variant">
                        {isVerified
                          ? `Tài khoản ${submittedEmail} đã được tạo.`
                          : `Liên kết hiệu lực trong ${countdown || "15:00"}`}
                      </p>
                    </div>
                    <span
                      className={`rounded-full px-2 py-1 text-xs font-bold ${
                        isVerified
                          ? "bg-success-container text-on-success-container"
                          : "bg-warning-container text-on-warning-container"
                      }`}
                    >
                      {isVerified ? "Đã tạo" : "Chờ xác minh"}
                    </span>
                  </div>
                  {!isVerified && pendingRegistration && (
                    <button
                      type="button"
                      onClick={resendVerification}
                      disabled={status.type === "loading"}
                      className="mt-4 w-full rounded-lg border border-[#d0a91f] px-3 py-2 text-sm font-bold hover:bg-white disabled:opacity-50"
                    >
                      Gửi lại thư xác nhận
                    </button>
                  )}
                </div>
              )}

              {status.message && (
                <p
                  className={`mt-5 rounded-xl px-4 py-3 text-sm font-bold ${
                    status.type === "error"
                      ? "bg-error-container text-on-error-container"
                      : status.type === "success"
                        ? "bg-success-container text-on-success-container"
                        : "bg-surface-container-high text-on-surface"
                  }`}
                >
                  {status.message}
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}

function AccountPage() {
  const { auth, logout, setOAuthSession } = useAuth();
  const navigate = useNavigate();
  const user = auth?.user;

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [status, setStatus] = useState({ type: "idle", message: "" });

  useEffect(() => {
    setFullName(user?.full_name || "");
  }, [user?.full_name]);

  async function handleUpdateName(event) {
    event.preventDefault();
    const trimmed = fullName.trim();
    if (trimmed.length < 2) {
      setStatus({ type: "error", message: "Họ tên cần ít nhất 2 ký tự." });
      return;
    }

    setStatus({ type: "loading", message: "Đang cập nhật tên..." });
    try {
      const res = await api.patch("/auth/me", { full_name: trimmed });
      setOAuthSession(auth?.accessToken || null, res.data);
      setStatus({
        type: "success",
        message: "Đã cập nhật tên hiển thị thành công.",
      });
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail || "Không thể cập nhật tên hiển thị.",
      });
    }
  }

  async function handleLogout() {
    if (typeof logout === "function") {
      await logout();
    }
    navigate("/login", { replace: true });
  }

  return (
    <main className="min-h-screen bg-[#f4f3ed] px-4 py-10 text-on-surface">
      <div className="mx-auto max-w-2xl rounded-[28px] border border-outline bg-white p-8 shadow-lg">
        <p className="text-sm font-bold text-[#a77b00]">KHU VỰC TÀI KHOẢN</p>
        <h1 className="mt-2 text-3xl font-black">{user?.full_name}</h1>
        <p className="mt-2 text-on-surface-variant">{user?.email}</p>

        <form onSubmit={handleUpdateName} className="mt-6 space-y-3">
          <label className="block">
            <span className="mb-2 block text-sm font-bold">Tên hiển thị</span>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Nhập họ và tên của bạn"
                className="velo-input flex-1"
                required
              />
              <button
                type="submit"
                disabled={status.type === "loading"}
                className="rounded-xl bg-[#f4c430] px-5 py-3 font-black text-[#3b3009] transition hover:bg-[#e6b91f] disabled:opacity-50"
              >
                {status.type === "loading" ? "Đang lưu..." : "Lưu tên"}
              </button>
            </div>
          </label>

          {status.message && (
            <p
              className={`rounded-xl px-4 py-2.5 text-sm font-bold ${
                status.type === "error"
                  ? "bg-error-container text-on-error-container"
                  : status.type === "success"
                    ? "bg-success-container text-on-success-container"
                    : "bg-surface-container-high text-on-surface"
              }`}
            >
              {status.message}
            </p>
          )}
        </form>

        <button
          type="button"
          onClick={handleLogout}
          className="mt-8 rounded-xl bg-[#1f2937] px-5 py-3 font-bold text-white"
        >
          Đăng xuất
        </button>
      </div>
    </main>
  );
}

export default function App() {
  return (
    <>
      <OAuthTokenSync />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/account"
          element={
            <ProtectedRoute>
              <AccountPage />
            </ProtectedRoute>
          }
        />
        <Route path="/" element={<Navigate to="/register" replace />} />
        <Route path="*" element={<Navigate to="/register" replace />} />
      </Routes>
    </>
  );
}
