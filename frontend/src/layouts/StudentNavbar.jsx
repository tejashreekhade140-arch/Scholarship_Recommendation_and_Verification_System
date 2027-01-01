
import "./StudentNavbar.css";
import { useNavigate } from "react-router-dom";
import { ChevronRight } from "lucide-react";

function StudentNavbar() {
  const navigate = useNavigate();

  const storedUser =
    sessionStorage.getItem("user") ||
    localStorage.getItem("user");

  let user = {};

  try {
    user = storedUser ? JSON.parse(storedUser) : {};
  } catch {
    user = {};
  }

  const userName =
  user.name ||
  user.full_name ||
  [user.first_name, user.last_name].filter(Boolean).join(" ") ||
  user.username ||
  "Student";

  const userInitials = userName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word.charAt(0).toUpperCase())
    .join("");

  return (
    <header className="student-navbar">

      <div className="student-navbar-right">

        <div className="student-navbar-profile">
          <div className="student-navbar-avatar">
            {userInitials || "S"}
          </div>

          <div className="student-navbar-user">
            <strong>{userName}</strong>
            <span>MCA Student</span>
          </div>
        </div>

        <button
          className="student-profile-toggle"
          onClick={() => navigate("/profile")}
          aria-label="View Student Profile"
          title="View Profile"
        >
          <ChevronRight size={22} />
        </button>

      </div>

    </header>
  );
}

export default StudentNavbar;
