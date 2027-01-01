import { useEffect, useState } from "react";

import {
  GraduationCap,
  Users,
  FileText,
  ShieldCheck,
  ArrowUpRight,
  Clock,
  CheckCircle,
  AlertCircle,
} from "lucide-react";

import api from "../../api/axios";
import "./AdminDashboard.css";

function getArray(data, keys = []) {
  if (Array.isArray(data)) return data;

  for (const key of keys) {
    if (Array.isArray(data?.[key])) {
      return data[key];
    }
  }

  return [];
}

function getNumber(data, keys, fallback = 0) {
  for (const key of keys) {
    const value = Number(data?.[key]);

    if (
      data?.[key] !== undefined &&
      data?.[key] !== null &&
      Number.isFinite(value)
    ) {
      return value;
    }
  }

  return fallback;
}

function AdminDashboard() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    const fetchDashboard = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("dashboard/admin/");

        if (active) {
          setDashboardData(response.data);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              err.response?.data?.message ||
              "Unable to load admin dashboard. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    fetchDashboard();

    return () => {
      active = false;
    };
  }, []);

  const data = dashboardData || {};
  const stats = data.stats || data.statistics || {};

  const scholarships = getArray(data, [
    "recent_scholarships",
    "scholarships",
  ]);

  const imports = getArray(data, [
    "recent_imports",
    "imports",
    "imported_scholarships",
  ]);

  const totalScholarships = getNumber(
    stats,
    ["total_scholarships", "scholarships_count"],
    getNumber(data, ["total_scholarships"], 0)
  );

  const totalStudents = getNumber(
    stats,
    ["total_students", "registered_students", "students_count"],
    getNumber(data, ["total_students", "registered_students"], 0)
  );

  const verifiedScholarships = getNumber(
    stats,
    ["verified_scholarships"],
    getNumber(data, ["verified_scholarships"], 0)
  );

  const pendingVerifications = getNumber(
    stats,
    ["pending_verifications"],
    getNumber(data, ["pending_verifications"], 0)
  );

  const pendingImports = getNumber(
    stats,
    ["pending_imports"],
    getNumber(data, ["pending_imports"], 0)
  );

  const activeStudents = getNumber(
    stats,
    ["active_students"],
    getNumber(data, ["active_students"], 0)
  );

  const studentsWithProfiles = getNumber(
    stats,
    ["students_with_profiles"],
    getNumber(data, ["students_with_profiles"], 0)
  );

  const statistics = [
    {
      title: "Total Scholarships",
      value: totalScholarships.toLocaleString("en-IN"),
      description: "Scholarship records",
      icon: GraduationCap,
      color: "blue",
    },
    {
      title: "Registered Students",
      value: totalStudents.toLocaleString("en-IN"),
      description: "Registered student accounts",
      icon: Users,
      color: "purple",
    },
    {
      title: "Verified Scholarships",
      value: verifiedScholarships.toLocaleString("en-IN"),
      description: "Verified scholarship records",
      icon: ShieldCheck,
      color: "green",
    },
    {
      title: "Pending Imports",
      value: pendingImports.toLocaleString("en-IN"),
      description: "Scholarship imports awaiting review",
      icon: FileText,
      color: "orange",
    },
  ];

  if (loading) {
    return (
      <div className="admin-dashboard">
        <div className="admin-dashboard-heading">
          <div>
            <h1>Dashboard</h1>
            <p>Loading admin dashboard...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="admin-dashboard">
        <div className="admin-dashboard-heading">
          <div>
            <h1>Dashboard</h1>
            <p>Unable to load dashboard information.</p>
          </div>
        </div>

        <div className="admin-dashboard-card">
          <AlertCircle size={24} />
          <p>{error}</p>

          <button
            type="button"
            onClick={() => window.location.reload()}
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="admin-dashboard">
      <div className="admin-dashboard-heading">
        <div>
          <h1>Dashboard</h1>
          <p>
            Welcome back! Here's what's happening with ScholarSpot.
          </p>
        </div>
      </div>

      {/* Dashboard Statistics */}
      <div className="admin-stats-grid">
        {statistics.map((item) => {
          const Icon = item.icon;

          return (
            <div className="admin-stat-card" key={item.title}>
              <div className={`admin-stat-icon ${item.color}`}>
                <Icon size={23} />
              </div>

              <div>
                <p className="admin-stat-title">{item.title}</p>
                <h2>{item.value}</h2>
                <span>{item.description}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Main Dashboard Content */}
      <div className="admin-dashboard-grid">

        {/* Recent Scholarships */}
        <section className="admin-dashboard-card scholarship-overview">
          <div className="admin-card-heading">
            <div>
              <h2>Recent Scholarships</h2>
              <p>Recently added scholarship records</p>
            </div>

            <ArrowUpRight size={20} />
          </div>

          <div className="admin-table-wrapper">
            <table className="admin-dashboard-table">
              <thead>
                <tr>
                  <th>Scholarship</th>
                  <th>Provider</th>
                  <th>Amount</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {scholarships.length > 0 ? (
                  scholarships.slice(0, 5).map((item, index) => (
                    <tr
                      key={
                        item.scholarship_id ||
                        item.id ||
                        index
                      }
                    >
                      <td>
                        {item.scholarship_name ||
                          item.name ||
                          "Untitled Scholarship"}
                      </td>

                      <td>
                        {item.provider_name ||
                          item.provider ||
                          "Not specified"}
                      </td>

                      <td>
                        {item.amount !== undefined &&
                        item.amount !== null &&
                        item.amount !== ""
                          ? `₹${Number(item.amount).toLocaleString("en-IN")}`
                          : "Not specified"}
                      </td>

                      <td>
                        <span
                          className={`admin-status ${String(
                            item.scholarship_status ||
                              item.status ||
                              "Pending"
                          )
                            .toLowerCase()
                            .replace(/\s+/g, "-")}`}
                        >
                          {item.scholarship_status ||
                            item.status ||
                            "Pending"}
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="4" style={{ textAlign: "center" }}>
                      No recent scholarship data available.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Recent Import Activity */}
        <section className="admin-dashboard-card activity-overview">
          <div className="admin-card-heading">
            <div>
              <h2>Recent Import Activity</h2>
              <p>Latest imported scholarship records</p>
            </div>
          </div>

          <div className="admin-activity-list">
            {imports.length > 0 ? (
              imports.slice(0, 5).map((item, index) => (
                <div
                  className="admin-activity-item"
                  key={item.id || item.import_id || index}
                >
                  <div className="admin-activity-icon">
                    <FileText size={19} />
                  </div>

                  <div>
                    <h4>
                      {item.scholarship_name ||
                        item.name ||
                        item.title ||
                        "Imported Scholarship"}
                    </h4>

                    <p>
                      {item.provider_name ||
                        item.provider ||
                        "Scholarship import"}
                    </p>

                    <span>
                      Status: {item.status || "Not specified"}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <p>No recent import activity available.</p>
            )}
          </div>
        </section>
      </div>

      {/* System Overview */}
      <section className="admin-system-overview">
        <h2>System Overview</h2>

        <div className="admin-system-items">
          <div>
            <CheckCircle size={20} />
            <span>
              {activeStudents} active students
            </span>
          </div>

          <div>
            <Users size={20} />
            <span>
              {studentsWithProfiles} students with completed profiles
            </span>
          </div>

          <div>
            <Clock size={20} />
            <span>
              {pendingVerifications} scholarships awaiting verification
            </span>
          </div>

          <div>
            <AlertCircle size={20} />
            <span>
              {pendingImports} scholarship imports awaiting review
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}

export default AdminDashboard;