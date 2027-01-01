
import { useState } from "react";
import {
  Mail,
  ArrowLeft,
  ShieldCheck,
  Eye,
  EyeOff,
} from "lucide-react";

import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import api from "../api/axios";
import "../Auth.css";

function ForgotPassword() {
  const navigate = useNavigate();

  const [step, setStep] = useState(1);

  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [resetToken, setResetToken] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const getErrorMessage = (error, fallback) => {
    const data = error.response?.data;

    if (!data) {
      return fallback;
    }

    if (typeof data === "string") {
      return data;
    }

    const mainMessage = data.message || data.detail || data.error;

    if (typeof mainMessage === "string") {
      return mainMessage;
    }

    if (Array.isArray(mainMessage)) {
      return mainMessage.join(" ");
    }

    for (const value of Object.values(data)) {
      if (typeof value === "string") {
        return value;
      }

      if (Array.isArray(value) && value.length > 0) {
        return value.join(" ");
      }
    }

    return fallback;
  };

  // STEP 1: SEND OTP
  const sendOTP = async (e) => {
    e.preventDefault();

    if (loading) return;

    const cleanEmail = email.trim();

    if (!cleanEmail) {
      setMessage("Please enter your registered email address.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      await api.post("auth/forgot-password/", {
        email: cleanEmail,
      });

      setEmail(cleanEmail);
      setStep(2);
      setOtp("");
      setResetToken("");

      setMessage(
        "If an account matches this email, an OTP will be sent. Please check your inbox."
      );
    } catch (error) {
      setMessage(
        getErrorMessage(
          error,
          "Unable to process your request. Please try again."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // STEP 2: VERIFY OTP
  const verifyOTP = async (e) => {
    e.preventDefault();

    if (loading) return;

    if (!/^\d{6}$/.test(otp)) {
      setMessage("Please enter a valid 6-digit OTP.");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const response = await api.post("auth/verify-otp/", {
        email,
        otp,
      });

      const token = response.data?.reset_token;

      if (!token) {
        throw new Error(
          "Reset token was not received from the server."
        );
      }

      setResetToken(token);
      setStep(3);
      setMessage("");
    } catch (error) {
      setMessage(
        getErrorMessage(
          error,
          "Invalid or expired OTP. Please try again."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // STEP 3: RESET PASSWORD
  const resetPassword = async (e) => {
    e.preventDefault();

    if (loading) return;

    setMessage("");

    if (password.length < 8) {
      setMessage("Password must contain at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setMessage("Passwords do not match.");
      return;
    }

    if (!resetToken) {
      setMessage("Please verify your OTP again.");
      setStep(2);
      return;
    }

    setLoading(true);

    try {
      await api.post("auth/reset-password/", {
        email,
        reset_token: resetToken,
        new_password: password,
        confirm_password: confirmPassword,
      });

      setOtp("");
      setPassword("");
      setConfirmPassword("");
      setResetToken("");

      setStep(4);
      setMessage("");
    } catch (error) {
      setMessage(
        getErrorMessage(
          error,
          "Password reset failed. Please try again."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout page="forgot-password">
      <div className="auth-heading">
        <span>ACCOUNT RECOVERY</span>

        <h2>
          {step === 1 && "Forgot your password?"}
          {step === 2 && "Verify your OTP"}
          {step === 3 && "Create new password"}
          {step === 4 && "Password reset successful!"}
        </h2>

        <p>
          {step === 1 &&
            "Enter your registered email address to receive a verification code."}

          {step === 2 &&
            `Enter the 6-digit code sent to ${email}.`}

          {step === 3 &&
            "Choose a new secure password for your account."}

          {step === 4 &&
            "Your password has been successfully updated."}
        </p>
      </div>

      {/* STEP 1: EMAIL */}
      {step === 1 && (
        <form onSubmit={sendOTP} className="auth-form">
          <div className="form-group">
            <label htmlFor="recovery-email">Email address</label>

            <div className="input-wrapper">
              <input
                id="recovery-email"
                type="email"
                placeholder="you@gmail.com"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  setMessage("");
                }}
                autoComplete="email"
                required
              />

              <Mail size={20} />
            </div>
          </div>

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading ? "Sending OTP..." : "Send OTP"}
          </button>
        </form>
      )}

      {/* STEP 2: OTP */}
      {step === 2 && (
        <form onSubmit={verifyOTP} className="auth-form">
          <div className="form-group">
            <label htmlFor="otp">Enter 6-digit OTP</label>

            <input
              id="otp"
              type="text"
              inputMode="numeric"
              maxLength={6}
              pattern="[0-9]{6}"
              placeholder="Enter OTP"
              value={otp}
              onChange={(e) => {
                setOtp(e.target.value.replace(/\D/g, ""));
                setMessage("");
              }}
              required
            />
          </div>

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading ? "Verifying..." : "Verify OTP"}
          </button>

          <button
            type="button"
            className="resend-otp"
            disabled={loading}
            onClick={sendOTP}
          >
            Resend OTP
          </button>
        </form>
      )}

      {/* STEP 3: NEW PASSWORD */}
      {step === 3 && (
        <form onSubmit={resetPassword} className="auth-form">
          <div className="form-group">
            <label htmlFor="new-password">New password</label>

            <div className="input-wrapper">
              <input
                id="new-password"
                type={showPassword ? "text" : "password"}
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  setMessage("");
                }}
                autoComplete="new-password"
                minLength={8}
                required
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() =>
                  setShowPassword((previous) => !previous)
                }
                aria-label={
                  showPassword ? "Hide password" : "Show password"
                }
              >
                {showPassword ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="confirm-new-password">
              Confirm new password
            </label>

            <div className="input-wrapper">
              <input
                id="confirm-new-password"
                type={showConfirmPassword ? "text" : "password"}
                placeholder="Re-enter your password"
                value={confirmPassword}
                onChange={(e) => {
                  setConfirmPassword(e.target.value);
                  setMessage("");
                }}
                autoComplete="new-password"
                required
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() =>
                  setShowConfirmPassword((previous) => !previous)
                }
                aria-label={
                  showConfirmPassword
                    ? "Hide confirm password"
                    : "Show confirm password"
                }
              >
                {showConfirmPassword ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading ? "Updating..." : "Reset Password"}
          </button>
        </form>
      )}

      {/* STEP 4: SUCCESS */}
      {step === 4 && (
        <div className="reset-success">
          <ShieldCheck size={55} />

          <h3>Password updated!</h3>

          <p>
            Your password has been successfully changed.
            You can now log in using your new password.
          </p>

          <button
            type="button"
            className="auth-submit login-reset-link"
            onClick={() => navigate("/login", { replace: true })}
          >
            Go to Login
          </button>
        </div>
      )}

      {message && (
        <p className="reset-message" role="alert">
          {message}
        </p>
      )}

      {step !== 4 && (
        <Link to="/login" className="back-login">
          <ArrowLeft size={17} />
          Back to Login
        </Link>
      )}
    </AuthLayout>
  );
}

export default ForgotPassword;
