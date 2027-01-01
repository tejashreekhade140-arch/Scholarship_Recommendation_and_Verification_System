
import { useState } from "react";
import { Outlet, Navigate } from "react-router-dom";

import StudentSidebar from "./StudentSidebar";
import StudentNavbar from "./StudentNavbar";

import "../App.css";

function StudentLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Check access token
  const accessToken =
    localStorage.getItem("access") ||
    sessionStorage.getItem("access");

  // Get logged-in user
  const storedUser =
    localStorage.getItem("user") ||
    sessionStorage.getItem("user");

  let user = null;

  try {
    user = storedUser ? JSON.parse(storedUser) : null;
  } catch {
    user = null;
  }

  // Allow only Student users
  if (!accessToken || user?.role !== "Student") {
    return <Navigate to="/login" replace />;
  }

  const openSidebar = () => {
    setSidebarOpen(true);
  };

  const closeSidebar = () => {
    setSidebarOpen(false);
  };

  return (
    <div className="student-layout">
      <StudentSidebar
        isOpen={sidebarOpen}
        closeSidebar={closeSidebar}
      />

      <div className="student-layout-main">
        <StudentNavbar openSidebar={openSidebar} />

        <main className="student-layout-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default StudentLayout;
