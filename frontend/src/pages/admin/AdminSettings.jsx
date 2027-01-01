
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Settings,
  User,
  Bell,
  Globe,
  LockKeyhole,
  LogOut,
  Save,
  LoaderCircle,
} from "lucide-react";

import api from "../../api/axios";
import "./AdminSettings.css";

function AdminSettings() {
  const navigate = useNavigate();

  const [admin, setAdmin] = useState({
    name: "",
    email: "",
  });

  const [passwords, setPasswords] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Fetch authenticated administrator details
  useEffect(() => {
    const fetchAdminDetails = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("auth/me/");
        const data = response.data?.user || response.data || {};

        setAdmin({
          name:
            data.name ||
            data.full_name ||
            data.username ||
            "",
          email: data.email || "",
        });
      } catch (err) {
        console.error("Error loading admin details:", err);

        setError(
          err.response?.data?.detail ||
            "Unable to load administrator information."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchAdminDetails();
  }, []);

  const handlePasswordChange = (event) => {
    const { name, value } = event.target;

    setPasswords((previous) => ({
      ...previous,
      [name]: value,
    }));

    setMessage("");
    setError("");
  };

  // Change administrator password
  const handleSave = async (event) => {
    event.preventDefault();

    setMessage("");
    setError("");

    if (
      !passwords.current_password ||
      !passwords.new_password ||
      !passwords.confirm_password
    ) {
      setError("Please fill in all password fields.");
      return;
    }

    if (passwords.new_password !== passwords.confirm_password) {
      setError("New password and confirm password do not match.");
      return;
    }

    if (passwords.new_password.length < 8) {
      setError("New password must contain at least 8 characters.");
      return;
    }

    try {
      setSaving(true);

      await api.post("auth/change-password/", {
        current_password: passwords.current_password,
        new_password: passwords.new_password,
        confirm_password: passwords.confirm_password,
      });

      setPasswords({
        current_password: "",
        new_password: "",
        confirm_password: "",
      });

      setMessage("Password changed successfully.");
    } catch (err) {
      console.error("Password change failed:", err);

      const responseData = err.response?.data;

      setError(
        responseData?.detail ||
          responseData?.message ||
          "Unable to change password. Please check your current password."
      );
    } finally {
      setSaving(false);
    }
  };

  // Logout administrator
  const handleLogout = async () => {
    try {
      setLoggingOut(true);

      await api.post("auth/logout/");
    } catch (err) {
      console.error("Logout API error:", err);
    } finally {
      // Clear locally stored authentication information
      localStorage.removeItem("access");
      localStorage.removeItem("refresh");
      sessionStorage.removeItem("access");
      sessionStorage.removeItem("refresh");

      setLoggingOut(false);
      navigate("/login", { replace: true });
    }
  };

  return (
    <div className="admin-settings-page">

      {/* Page Header */}

      <div className="admin-settings-heading">
        <div>
          <h1>Admin Settings</h1>
          <p>
            Manage your administrator account and account security.
          </p>
        </div>

        <div className="admin-settings-heading-icon">
          <Settings size={24} />
        </div>
      </div>

      {/* Administrator Profile */}

      <section className="admin-settings-card">

        <div className="admin-settings-section-heading">
          <div className="admin-settings-section-icon">
            <User size={20} />
          </div>

          <div>
            <h2>Administrator Profile</h2>
            <p>
              Your authenticated administrator account information.
            </p>
          </div>
        </div>

        {loading ? (
          <p>Loading administrator information...</p>
        ) : (
          <div className="admin-settings-fields">

            <div className="admin-settings-field">
              <label>Full Name</label>
              <input
                type="text"
                value={admin.name || "Not available"}
                readOnly
              />
            </div>

            <div className="admin-settings-field">
              <label>Email Address</label>
              <input
                type="email"
                value={admin.email || "Not available"}
                readOnly
              />
            </div>

          </div>
        )}

      </section>

      {/* Platform Information */}

      <section className="admin-settings-card">

        <div className="admin-settings-section-heading">
          <div className="admin-settings-section-icon">
            <Globe size={20} />
          </div>

          <div>
            <h2>Platform Information</h2>
            <p>
              General information about the ScholarSpot platform.
            </p>
          </div>
        </div>

        <div className="admin-settings-fields">

          <div className="admin-settings-field">
            <label>Platform Name</label>
            <input
              type="text"
              value="ScholarSpot"
              readOnly
            />
          </div>

          <div className="admin-settings-field">
            <label>Account Role</label>
            <input
              type="text"
              value="Administrator"
              readOnly
            />
          </div>

        </div>

      </section>

      {/* Notification Information */}

      <section className="admin-settings-card">

        <div className="admin-settings-section-heading">
          <div className="admin-settings-section-icon">
            <Bell size={20} />
          </div>

          <div>
            <h2>Notification Management</h2>
            <p>
              Monitor scholarship reminders and notification delivery.
            </p>
          </div>
        </div>

        <div className="admin-settings-fields">
          <p>
            Visit Notifications & Reminders to monitor reminder
            schedules, delivery methods, and notification statuses.
          </p>

          <button
            type="button"
            className="admin-settings-save-btn"
            onClick={() => navigate("/admin/notifications")}
          >
            <Bell size={17} />
            View Notifications
          </button>
        </div>

      </section>

      {/* Change Password */}

      <form onSubmit={handleSave}>

        <section className="admin-settings-card">

          <div className="admin-settings-section-heading">
            <div className="admin-settings-section-icon">
              <LockKeyhole size={20} />
            </div>

            <div>
              <h2>Change Password</h2>
              <p>
                Update your administrator account password securely.
              </p>
            </div>
          </div>

          <div className="admin-settings-fields">

            <div className="admin-settings-field">
              <label htmlFor="current_password">
                Current Password
              </label>

              <input
                id="current_password"
                name="current_password"
                type="password"
                value={passwords.current_password}
                onChange={handlePasswordChange}
                placeholder="Enter current password"
                autoComplete="current-password"
                required
              />
            </div>

            <div className="admin-settings-field">
              <label htmlFor="new_password">
                New Password
              </label>

              <input
                id="new_password"
                name="new_password"
                type="password"
                value={passwords.new_password}
                onChange={handlePasswordChange}
                placeholder="Enter new password"
                autoComplete="new-password"
                minLength={8}
                required
              />
            </div>

            <div className="admin-settings-field">
              <label htmlFor="confirm_password">
                Confirm New Password
              </label>

              <input
                id="confirm_password"
                name="confirm_password"
                type="password"
                value={passwords.confirm_password}
                onChange={handlePasswordChange}
                placeholder="Confirm new password"
                autoComplete="new-password"
                minLength={8}
                required
              />
            </div>

          </div>

          {message && (
            <div className="admin-settings-message" role="status">
              {message}
            </div>
          )}

          {error && (
            <div className="admin-settings-message" role="alert">
              {error}
            </div>
          )}

          <div className="admin-settings-actions">

            <button
              type="submit"
              className="admin-settings-save-btn"
              disabled={saving}
            >
              {saving ? (
                <LoaderCircle size={17} />
              ) : (
                <Save size={17} />
              )}

              {saving ? "Updating..." : "Update Password"}
            </button>

          </div>

        </section>

      </form>

      {/* Logout */}

      <section className="admin-settings-card">

        <div className="admin-settings-section-heading">
          <div className="admin-settings-section-icon">
            <LogOut size={20} />
          </div>

          <div>
            <h2>Logout</h2>
            <p>
              Sign out from your administrator account.
            </p>
          </div>
        </div>

        <div className="admin-settings-actions">

          <button
            type="button"
            className="admin-settings-reset-btn"
            onClick={handleLogout}
            disabled={loggingOut}
          >
            <LogOut size={17} />
            {loggingOut ? "Logging out..." : "Logout"}
          </button>

        </div>

      </section>

    </div>
  );
}

export default AdminSettings;
