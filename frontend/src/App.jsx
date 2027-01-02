import { useEffect, useMemo, useRef, useState } from "react";
import {
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import api from "./services/api";
import ProtectedRoute from "./components/ProtectedRoute";
import ChatWidget from "./components/chat/ChatWidget";
import AssistantPage from "./pages/AssistantPage";
import LoginPage from "./pages/LoginPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import useAuth from "./hooks/useAuth";

function BrandHeader({ rightText, rightLinkText, rightLinkTo }) {
  return (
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

        {rightLinkText && rightLinkTo && (
          <p className="text-sm text-[#4b5563]">
            {rightText && <span>{rightText} </span>}
            <Link
              to={rightLinkTo}
              className="font-semibold text-[#111827] hover:text-[#1b7a3d] hover:underline"
            >
              {rightLinkText}
            </Link>
          </p>
        )}
      </div>
    </header>
  );
}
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
  const avatarInitial = (submittedEmail || "M").charAt(0).toUpperCase();

  return (
    <div className="min-h-screen bg-[#f7f8f7] text-[#111827]">
      <BrandHeader
        rightText="Đã có tài khoản?"
        rightLinkText="Đăng nhập"
        rightLinkTo="/login"
      />

      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        {/* Card 1: Form tạo tài khoản */}
        <section className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
          <h1 className="text-2xl font-extrabold tracking-tight text-[#111827]">
            Tạo tài khoản XedapVN
          </h1>
          <p className="mt-1 text-sm text-[#6b7280]">
            Theo dõi đơn hàng, lưu sổ địa chỉ và nhận lịch sử tư vấn AI Chatbot.
          </p>

          <form onSubmit={register} className="mt-6 space-y-4">
            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                Họ và tên
              </span>
              <input
                name="fullName"
                value={form.fullName}
                onChange={updateField}
                placeholder="Nguyễn Minh Tuấn"
                className="velo-input"
              />
              {form.fullName && (
                <span
                  className={`mt-1 block text-xs font-medium ${
                    form.fullName.trim().length >= 2
                      ? "text-[#1b7a3d]"
                      : "text-[#dc2626]"
                  }`}
                >
                  {form.fullName.trim().length >= 2
                    ? "Hợp lệ"
                    : "Họ và tên cần ít nhất 2 ký tự"}
                </span>
              )}
            </label>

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
                className={`velo-input ${
                  form.email && !emailValid
                    ? "!border-[#dc2626] focus:!shadow-[0_0_0_3px_rgba(220,38,38,0.12)]"
                    : ""
                }`}
              />
              {form.email && !emailValid && (
                <span className="mt-1 block text-xs font-medium text-[#dc2626]">
                  Định dạng thư điện tử chưa đúng
                </span>
              )}
            </label>

            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                Mật khẩu
              </span>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  name="password"
                  value={form.password}
                  onChange={updateField}
                  placeholder="••••••••••"
                  className="velo-input pr-14"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((visible) => !visible)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-[#6b7280] hover:text-[#111827]"
                >
                  {showPassword ? "Ẩn" : "Hiện"}
                </button>
              </div>

              <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                <span
                  className={
                    passwordChecks.length
                      ? "font-medium text-[#1b7a3d]"
                      : "text-[#6b7280]"
                  }
                >
                  {passwordChecks.length ? "✓" : "○"} Tối thiểu 8 ký tự
                </span>
                <span
                  className={
                    passwordChecks.uppercase && passwordChecks.number
                      ? "font-medium text-[#1b7a3d]"
                      : "text-[#6b7280]"
                  }
                >
                  {passwordChecks.uppercase && passwordChecks.number
                    ? "✓"
                    : "○"}{" "}
                  Có chữ hoa và số
                </span>
              </div>
            </label>

            <button
              type="submit"
              disabled={!formValid || status.type === "loading"}
              className="mt-2 w-full rounded-lg bg-[#1b7a3d] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#145f2f] disabled:cursor-not-allowed disabled:opacity-50"
            >
              Đăng ký và gửi mail xác nhận
            </button>
          </form>

          {status.message && (
            <div
              className={`mt-4 rounded-xl px-4 py-3 text-sm font-medium ${
                status.type === "error"
                  ? "border border-[#fecaca] bg-[#fef2f2] text-[#b91c1c]"
                  : status.type === "success"
                    ? "border border-[#bbf7d0] bg-[#e8f5ec] text-[#166534]"
                    : "bg-[#f3f4f6] text-[#374151]"
              }`}
            >
              <p>{status.message}</p>
              {status.type === "error" &&
                status.message.toLowerCase().includes("đã được đăng ký") && (
                  <Link
                    to="/login"
                    state={{ email: form.email.trim().toLowerCase() }}
                    className="mt-1 inline-block font-semibold underline"
                  >
                    Chuyển sang đăng nhập
                  </Link>
                )}
            </div>
          )}
        </section>

        {/* Card 2: Trạng thái xác thực thư điện tử */}
        <section className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
          <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#e8f5ec] text-base font-bold text-[#1b7a3d]">
            {avatarInitial}
          </div>

          <h2 className="mt-4 text-xl font-extrabold text-[#111827]">
            Trạng thái xác thực thư điện tử
          </h2>
          <p className="mt-1 text-sm text-[#6b7280]">
            Sau khi gửi biểu mẫu, hệ thống tạo tài khoản ở trạng thái{" "}
            <strong className="font-semibold text-[#111827]">
              Chờ kích hoạt
            </strong>{" "}
            và gửi liên kết xác thực qua{" "}
            <strong className="font-semibold text-[#111827]">
              Hộp thư điện tử
            </strong>
            .
          </p>

          <div className="mt-4 rounded-xl border border-[#e5e7eb] bg-[#fafafa] px-4 py-3 text-xs">
            <p className="font-semibold text-[#111827]">
              Đã gửi tới: {submittedEmail || "Chưa có yêu cầu mới"}
            </p>
            <p className="mt-1 text-[#6b7280]">
              {isVerified
                ? "Trạng thái: Đã kích hoạt"
                : submittedEmail
                  ? `Hiệu lực liên kết: ${countdown || "15:00"} phút · Trạng thái: Đã gửi`
                  : "Nhập thông tin phía trên để nhận liên kết xác thực."}
            </p>
          </div>

          <button
            type="button"
            onClick={resendVerification}
            disabled={
              isVerified || !pendingRegistration || status.type === "loading"
            }
            className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg border border-[#d1d5db] bg-white px-4 py-2.5 text-sm font-semibold text-[#111827] transition hover:bg-[#f9fafb] disabled:cursor-not-allowed disabled:opacity-50"
          >
            <span>↻</span>
            <span>Gửi lại thư xác nhận</span>
          </button>
        </section>

        <footer className="pb-4 text-center text-xs text-[#6b7280]">
          XedapVN — Cửa hàng xe đạp và phụ tùng · Bảo mật tài khoản đa lớp
        </footer>
      </main>
    </div>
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
    <div className="min-h-screen bg-[#f7f8f7] text-[#111827]">
      <BrandHeader />

      <main className="mx-auto max-w-2xl px-4 py-10">
        <div className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
          <span className="inline-block rounded-full bg-[#e8f5ec] px-3 py-1 text-xs font-semibold text-[#1b7a3d]">
            KHU VỰC TÀI KHOẢN
          </span>
          <h1 className="mt-3 text-2xl font-extrabold text-[#111827]">
            {user?.full_name}
          </h1>
          <p className="mt-1 text-sm text-[#6b7280]">{user?.email}</p>

          <form onSubmit={handleUpdateName} className="mt-6 space-y-3">
            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                Tên hiển thị
              </span>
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
                  className="rounded-lg bg-[#1b7a3d] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#145f2f] disabled:opacity-50"
                >
                  {status.type === "loading" ? "Đang lưu..." : "Lưu tên"}
                </button>
              </div>
            </label>

            {status.message && (
              <p
                className={`rounded-xl px-4 py-2.5 text-sm font-medium ${
                  status.type === "error"
                    ? "border border-[#fecaca] bg-[#fef2f2] text-[#b91c1c]"
                    : status.type === "success"
                      ? "border border-[#bbf7d0] bg-[#e8f5ec] text-[#166534]"
                      : "bg-[#f3f4f6] text-[#374151]"
                }`}
              >
                {status.message}
              </p>
            )}
          </form>

          <button
            type="button"
            onClick={handleLogout}
            className="mt-8 rounded-lg bg-[#111827] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1f2937]"
          >
            Đăng xuất
          </button>
        </div>

        <footer className="mt-6 text-center text-xs text-[#6b7280]">
          XedapVN — Cửa hàng xe đạp và phụ tùng · Bảo mật tài khoản đa lớp
        </footer>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <>
      <OAuthTokenSync />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/account"
          element={
            <ProtectedRoute>
              <AccountPage />
            </ProtectedRoute>
          }
        />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/" element={<Navigate to="/register" replace />} />
        <Route path="*" element={<Navigate to="/register" replace />} />
      </Routes>
      <ChatWidget />
    </>
  );
}
