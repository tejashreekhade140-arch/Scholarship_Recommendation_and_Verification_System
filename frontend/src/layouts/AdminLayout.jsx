
import { useState } from "react";
import { Outlet, Navigate } from "react-router-dom";
import { Menu } from "lucide-react";

import AdminSidebar from "../pages/admin/AdminSidebar.jsx";
import "./AdminLayout.css";

function AdminLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Get access token
  const accessToken =
    localStorage.getItem("access") ||
    sessionStorage.getItem("access");

  // Get stored user details
  const storedUser =
    localStorage.getItem("user") ||
    sessionStorage.getItem("user");

  let user = null;

  try {
    user = storedUser ? JSON.parse(storedUser) : null;
  } catch {
    user = null;
  }

  // Check authentication
  if (!accessToken || !user) {
    return <Navigate to="/login" replace />;
  }

  // Check admin permission
  if (user.role?.toLowerCase() !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="admin-layout">

      <AdminSidebar
        isOpen={sidebarOpen}
        closeSidebar={() => setSidebarOpen(false)}
      />

      <div className="admin-layout-main">

        <header className="admin-topbar">

          <button
            type="button"
            className="admin-menu-button"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open admin menu"
          >
            <Menu size={22} />
          </button>

          <h3>Admin Panel</h3>

          <span>Administrator</span>

        </header>

        <main className="admin-layout-content">
          <Outlet />
        </main>

      </div>
    </div>
  );
}

export default AdminLayout;
