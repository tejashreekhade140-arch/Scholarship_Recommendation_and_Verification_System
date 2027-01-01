
import { useState } from "react";
import { Mail, Eye, EyeOff } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import AuthLayout from "../components/AuthLayout";
import { loginUser } from "../api/auth";
import "../Auth.css";

function Login() {
  const navigate = useNavigate();

  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);

  const [formData, setFormData] = useState({
    email: "",
    password: "",
    remember: false,
  });

  const handleChange = (e) => {
    const { name, value, checked, type } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.email.trim() || !formData.password) {
      alert("Please enter your email and password.");
      return;
    }

    try {
      setLoading(true);

      const data = await loginUser(
        formData.email.trim(),
        formData.password,
        formData.remember
      );

      if (!data?.user || !data?.tokens?.access) {
        throw new Error("Invalid response received from the server.");
      }

      const storage = formData.remember
        ? localStorage
        : sessionStorage;

      storage.setItem("user", JSON.stringify(data.user));

      const role = String(data.user.role || "").toLowerCase();

      if (role === "admin") {
        navigate("/admin/dashboard", { replace: true });
      } else if (role === "student") {
        navigate("/dashboard", { replace: true });
      } else {
        alert("Unknown user role. Please contact support.");
      }
    } catch (error) {
      const errorData = error.response?.data;

      const message =
        errorData?.detail ||
        errorData?.error ||
        errorData?.non_field_errors?.[0] ||
        error.message ||
        "Login failed. Please check your email and password.";

      alert(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout page="login">
      <div className="auth-heading">
        <span>WELCOME TO SCHOLARSPOT</span>

        <h2>Welcome Back</h2>

        <p>
          Log in to continue your ScholarSpot journey.
        </p>
      </div>

      <form className="auth-form" onSubmit={handleSubmit}>
        {/* EMAIL */}
        <div className="form-group">
          <label htmlFor="email">Email Address</label>

          <div className="input-wrapper email-input-wrapper">
            <Mail size={19} className="email-icon" />

            <input
              id="email"
              type="email"
              name="email"
              placeholder="Enter your email"
              value={formData.email}
              onChange={handleChange}
              autoComplete="email"
              required
            />
          </div>
        </div>

        {/* PASSWORD */}
        <div className="form-group">
          <label htmlFor="password">Password</label>

          <div className="input-wrapper">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              name="password"
              placeholder="Enter your password"
              value={formData.password}
              onChange={handleChange}
              autoComplete="current-password"
              required
            />

            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={
                showPassword ? "Hide password" : "Show password"
              }
            >
              {showPassword ? (
                <EyeOff size={19} />
              ) : (
                <Eye size={19} />
              )}
            </button>
          </div>
        </div>

        {/* OPTIONS */}
        <div className="form-options">
          <label className="remember-option">
            <input
              type="checkbox"
              name="remember"
              checked={formData.remember}
              onChange={handleChange}
            />

            Remember me
          </label>

          <Link to="/forgot-password">
            Forgot Password?
          </Link>
        </div>

        {/* LOGIN BUTTON */}
        <button
          type="submit"
          className="auth-submit"
          disabled={loading}
        >
          {loading ? "Logging in..." : "Login"}
        </button>
      </form>

      {/* REGISTER LINK */}
      <p className="auth-switch">
        Don't have an account?{" "}
        <Link to="/register">Create Account</Link>
      </p>
    </AuthLayout>
  );
}

export default Login;
