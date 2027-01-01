
import { NavLink, useNavigate } from "react-router-dom";

import {
  LayoutDashboard,
  GraduationCap,
  Users,
  FileText,
  Settings,
  LogOut,
  BarChart3,
  Bell,
  X,
} from "lucide-react";

import "./AdminSidebar.css";

function AdminSidebar({ isOpen, closeSidebar }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");

    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");
    sessionStorage.removeItem("user");

    navigate("/login", { replace: true });
  };

  const menuItems = [
    {
      title: "Dashboard",
      path: "/admin/dashboard",
      icon: LayoutDashboard,
    },
    {
      title: "Scholarships",
      path: "/admin/scholarships",
      icon: GraduationCap,
    },
    {
      title: "Students",
      path: "/admin/students",
      icon: Users,
    },
    {
      title: "Imported Scholarship Review",
      path: "/admin/imports",
      icon: FileText,
    },
    {
      title: "Notifications & Reminders",
      path: "/admin/notifications",
      icon: Bell,
    },
    {
      title: "Reports & Analytics",
      path: "/admin/reports",
      icon: BarChart3,
    },
    {
      title: "Settings",
      path: "/admin/settings",
      icon: Settings,
    },
  ];

  return (
    <>
      {isOpen && (
        <div
          className="admin-sidebar-overlay"
          onClick={closeSidebar}
        />
      )}

      <aside
        className={`admin-sidebar ${
          isOpen ? "admin-sidebar-open" : ""
        }`}
      >
        <div className="admin-sidebar-header">
          <h2>ScholarSpot</h2>

          <button
            className="admin-sidebar-close"
            onClick={closeSidebar}
          >
            <X size={22} />
          </button>
        </div>

        <div className="admin-sidebar-label">
          ADMIN PANEL
        </div>

        <nav className="admin-sidebar-menu">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end
                className={({ isActive }) =>
                  `admin-sidebar-link ${
                    isActive ? "active" : ""
                  }`
                }
                onClick={closeSidebar}
              >
                <Icon size={19} />
                <span>{item.title}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="admin-sidebar-bottom">
          <button
            className="admin-sidebar-logout"
            onClick={handleLogout}
          >
            <LogOut size={19} />
            <span>Logout</span>
          </button>
        </div>
      </aside>
    </>
  );
}

export default AdminSidebar;
