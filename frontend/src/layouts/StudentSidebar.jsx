
import { NavLink, useNavigate } from "react-router-dom";

import {
  LayoutDashboard,
  UserRound,
  Search,
  Sparkles,
  Award,
  CircleCheck,
  Bell,
  Settings,
  LogOut,
  X
} from "lucide-react";

function StudentSidebar({ isOpen, closeSidebar }) {
  const navigate = useNavigate();

  const menuItems = [
    {
      name: "Dashboard",
      path: "/dashboard",
      icon: LayoutDashboard
    },
    {
      name: "My Profile",
      path: "/profile",
      icon: UserRound
    },
    {
      name: "Explore Scholarships",
      path: "/explore",
      icon: Search
    },
    {
      name: "Recommended Scholarships",
      path: "/recommended",
      icon: Sparkles
    },
    {
      name: "Saved Scholarships",
      path: "/saved",
      icon: Award
    },
    {
      name: "Reminders",
      path: "/reminders",
      icon: Bell
    },
    {
      name: "Eligibility Analysis",
      path: "/eligibility",
      icon: CircleCheck
    },
    {
      name: "Settings",
      path: "/settings",
      icon: Settings
    }
  ];

  const handleLogout = () => {
    // Clear authentication data
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");

    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");
    sessionStorage.removeItem("user");

    closeSidebar();
    navigate("/login", { replace: true });
  };

  return (
    <>
      {isOpen && (
        <div
          className="student-sidebar-overlay"
          onClick={closeSidebar}
        />
      )}

      <aside
        className={`student-sidebar ${
          isOpen ? "student-sidebar-open" : ""
        }`}
      >
        <div className="student-sidebar-header">
          <span>STUDENT PORTAL</span>

          <button
            className="student-sidebar-close"
            onClick={closeSidebar}
            aria-label="Close sidebar"
          >
            <X size={22} />
          </button>
        </div>

        <nav className="student-sidebar-nav">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end
                onClick={closeSidebar}
                className={({ isActive }) =>
                  `student-sidebar-link ${
                    isActive ? "active" : ""
                  }`
                }
              >
                <Icon size={21} />
                <span>{item.name}</span>
              </NavLink>
            );
          })}

          <button
            className="student-sidebar-link student-logout-link"
            onClick={handleLogout}
          >
            <LogOut size={21} />
            <span>Logout</span>
          </button>
        </nav>
      </aside>
    </>
  );
}

export default StudentSidebar;
