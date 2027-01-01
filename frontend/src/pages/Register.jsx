
import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import AuthLayout from "../components/AuthLayout";
import api from "../api/axios";
import "../Auth.css";

function Register() {
  const navigate = useNavigate();

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [formData, setFormData] = useState({
    fullName: "",
    email: "",
    password: "",
    confirmPassword: "",
    agree: false,
  });

  const handleChange = (e) => {
    const { name, value, checked, type } = e.target;

    setFormData((previous) => ({
      ...previous,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const getErrorMessage = (responseData) => {
    if (!responseData) {
      return "Unable to connect to the server. Please try again.";
    }

    if (typeof responseData === "string") {
      return responseData;
    }

    const message =
      responseData.detail ||
      responseData.error ||
      responseData.message;

    if (typeof message === "string") {
      return message;
    }

    if (Array.isArray(message)) {
      return message.join(" ");
    }

    for (const value of Object.values(responseData)) {
      if (typeof value === "string") {
        return value;
      }

      if (Array.isArray(value) && value.length > 0) {
        return value.join(" ");
      }
    }

    return "Registration failed. Please check your details.";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    const name = formData.fullName.trim();
    const email = formData.email.trim();

    if (!name || !email) {
      setError("Please enter your name and email address.");
      return;
    }

    if (formData.password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (formData.password !== formData.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (!formData.agree) {
      setError("Please accept the Terms of Use and Privacy Policy.");
      return;
    }

    try {
      setLoading(true);

      await api.post("auth/register/", {
        name,
        email,
        password: formData.password,
        confirm_password: formData.confirmPassword,
      });

      alert("Account created successfully. Please log in.");

      navigate("/login", { replace: true });
    } catch (err) {
      setError(getErrorMessage(err.response?.data));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout page="register">
      <div className="auth-heading">
        <span>START YOUR JOURNEY</span>

        <h2>Create your account</h2>

        <p>It only takes a minute to get started.</p>
      </div>

      <form onSubmit={handleSubmit} className="auth-form">
        {/* FULL NAME */}
        <div className="form-group">
          <label htmlFor="fullName">Full name</label>

          <input
            id="fullName"
            type="text"
            name="fullName"
            placeholder="Enter your full name"
            value={formData.fullName}
            onChange={handleChange}
            autoComplete="name"
            required
          />
        </div>

        {/* EMAIL */}
        <div className="form-group">
          <label htmlFor="email">Email address</label>

          <input
            id="email"
            type="email"
            name="email"
            placeholder="you@gmail.com"
            value={formData.email}
            onChange={handleChange}
            autoComplete="email"
            required
          />
        </div>

        {/* PASSWORD */}
        <div className="form-group">
          <label htmlFor="password">Password</label>

          <div className="input-wrapper">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              name="password"
              placeholder="At least 8 characters"
              value={formData.password}
              onChange={handleChange}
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

        {/* CONFIRM PASSWORD */}
        <div className="form-group">
          <label htmlFor="confirmPassword">Confirm password</label>

          <div className="input-wrapper">
            <input
              id="confirmPassword"
              type={showConfirmPassword ? "text" : "password"}
              name="confirmPassword"
              placeholder="Re-enter your password"
              value={formData.confirmPassword}
              onChange={handleChange}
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

        {/* TERMS */}
        <label className="terms-option">
          <input
            type="checkbox"
            name="agree"
            checked={formData.agree}
            onChange={handleChange}
          />

          <span>
            I agree to the Terms of Use and Privacy Policy.
          </span>
        </label>

        {/* ERROR MESSAGE */}
        {error && (
          <p className="auth-error" role="alert">
            {error}
          </p>
        )}

        {/* REGISTER BUTTON */}
        <button
          type="submit"
          className="auth-submit"
          disabled={loading}
        >
          {loading ? "Creating account..." : "Create account"}
        </button>
      </form>

      <p className="auth-switch">
        Already have an account?
        <Link to="/login"> Log in</Link>
      </p>
    </AuthLayout>
  );
}

export default Register;
