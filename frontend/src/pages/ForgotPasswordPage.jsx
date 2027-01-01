import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../services/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [status, setStatus] = useState({ type: "idle", message: "" });
  const navigate = useNavigate();

  const emailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  const passwordChecks = useMemo(
    () => ({
      length: password.length >= 8,
      uppercase: /[A-Z]/.test(password),
      number: /[0-9]/.test(password),
    }),
    [password],
  );
  const passwordValid =
    passwordChecks.length && passwordChecks.uppercase && passwordChecks.number;
  const confirmValid =
    confirmPassword.length > 0 && confirmPassword === password;

  async function sendOtp(event) {
    event.preventDefault();
    if (!emailValid) {
      setStatus({ type: "error", message: "Vui lòng nhập email hợp lệ." });
      return;
    }
    setStatus({ type: "loading", message: "Đang gửi mã OTP..." });
    try {
      const res = await api.post("/auth/forgot-password", { email });
      setOtpSent(true);
      setStatus({
        type: "success",
        message: res.data.message || "Đã gửi mã OTP tới hộp thư của bạn.",
      });
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail ||
          "Không thể gửi mã OTP. Vui lòng thử lại.",
      });
    }
  }

  async function resetPassword(event) {
    event.preventDefault();
    if (!/^[0-9]{6}$/.test(otp)) {
      setStatus({ type: "error", message: "Mã OTP phải gồm 6 chữ số." });
      return;
    }
    if (!passwordValid) {
      setStatus({
        type: "error",
        message: "Mật khẩu mới cần 8 ký tự, chữ hoa và chữ số.",
      });
      return;
    }
    if (!confirmValid) {
      setStatus({ type: "error", message: "Mật khẩu xác nhận không khớp." });
      return;
    }

    setStatus({ type: "loading", message: "Đang cập nhật mật khẩu..." });
    try {
      const res = await api.post("/auth/reset-password", {
        email,
        otp,
        new_password: password,
        confirm_password: confirmPassword,
      });
      setStatus({
        type: "success",
        message: res.data.message || "Cập nhật mật khẩu thành công.",
      });
      window.setTimeout(() => navigate("/login", { replace: true }), 900);
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err.response?.data?.detail ||
          "Không thể cập nhật mật khẩu. Vui lòng thử lại.",
      });
    }
  }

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

          <Link
            to="/login"
            className="text-sm font-semibold text-[#4b5563] hover:text-[#1b7a3d] hover:underline"
          >
            Quay lại Đăng nhập
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8">
        <div className="grid items-start gap-6 md:grid-cols-2">
          {/* Cột 1: Bước 1 / 2 - Gửi OTP */}
          <section className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded-full bg-[#e8f5ec] px-3 py-1 text-xs font-bold text-[#166534]">
                Bước 1 / 2 · Gửi OTP
              </span>
              <span className="text-xs text-[#6b7280]">
                Gửi mã xác thực qua hộp thư
              </span>
            </div>

            <h1 className="mt-4 text-2xl font-extrabold tracking-tight text-[#111827]">
              Quên mật khẩu
            </h1>
            <p className="mt-2 text-sm text-[#6b7280]">
              Nhập thư điện tử đã đăng ký để nhận mã OTP 6 số hoặc liên kết đặt
              lại mật khẩu qua hộp thư của bạn.
            </p>

            <form onSubmit={sendOtp} className="mt-6 space-y-4">
              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                  Thư điện tử tài khoản
                </span>
                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="tuan.nguyen@gmail.com"
                  className="velo-input"
                  required
                />
                {email && !emailValid && (
                  <span className="mt-1 block text-xs font-medium text-[#dc2626]">
                    Địa chỉ email chưa hợp lệ
                  </span>
                )}
              </label>

              <button
                type="submit"
                disabled={!emailValid || status.type === "loading"}
                className="w-full rounded-lg bg-[#1b7a3d] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#145f2f] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {otpSent
                  ? "Gửi lại mã OTP qua thư điện tử"
                  : "Gửi mã OTP qua thư điện tử"}
              </button>
            </form>

            {status.message && (
              <div
                className={`mt-4 flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium ${
                  status.type === "error"
                    ? "border border-[#fecaca] bg-[#fef2f2] text-[#b91c1c]"
                    : status.type === "success"
                      ? "border border-[#bbf7d0] bg-[#e8f5ec] text-[#166534]"
                      : "bg-[#f3f4f6] text-[#374151]"
                }`}
              >
                {status.type === "success" && (
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-[#166534] text-xs font-bold">
                    ✓
                  </span>
                )}
                <span>{status.message}</span>
              </div>
            )}
          </section>

          {/* Cột 2: Bước 2 / 2 - Đặt lại mật khẩu */}
          <section className="rounded-2xl border border-[#e5e7eb] bg-white p-6 shadow-xs sm:p-8">
            <span className="inline-block rounded-full bg-[#111827] px-3 py-1 text-xs font-bold text-white">
              Bước 2 / 2 · Đặt lại mật khẩu
            </span>

            <h2 className="mt-4 text-2xl font-extrabold tracking-tight text-[#111827]">
              Xác nhận OTP và mật khẩu mới
            </h2>

            <form onSubmit={resetPassword} className="mt-6 space-y-4">
              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                  Mã OTP
                </span>
                <input
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  value={otp}
                  onChange={(event) =>
                    setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))
                  }
                  placeholder="482910"
                  className="velo-input tracking-[0.35em]"
                  required
                />
              </label>

              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                  Mật khẩu mới
                </span>
                <input
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="••••••••••••"
                  className="velo-input"
                  required
                />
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
                          ? "font-semibold text-[#1b7a3d]"
                          : "text-[#6b7280]"
                      }
                    >
                      {valid ? "✓" : "○"} {label}
                    </span>
                  ))}
                </div>
              </label>

              <label className="block">
                <span className="mb-1.5 block text-sm font-semibold text-[#111827]">
                  Xác nhận mật khẩu mới
                </span>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="••••••••••••"
                  className="velo-input"
                  required
                />
                {confirmPassword && !confirmValid && (
                  <span className="mt-1 block text-xs font-medium text-[#dc2626]">
                    Mật khẩu xác nhận không khớp
                  </span>
                )}
              </label>

              <button
                type="submit"
                disabled={
                  !emailValid ||
                  otp.length !== 6 ||
                  !passwordValid ||
                  !confirmValid ||
                  status.type === "loading"
                }
                className="mt-2 w-full rounded-lg bg-[#111827] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#1f2937] disabled:cursor-not-allowed disabled:opacity-50"
              >
                Cập nhật mật khẩu
              </button>
            </form>
          </section>
        </div>

        <footer className="mt-8 text-center text-xs text-[#6b7280]">
          XedapVN — Cửa hàng xe đạp và phụ tùng · Khôi phục mật khẩu qua hộp thư
        </footer>
      </main>
    </div>
  );
}
