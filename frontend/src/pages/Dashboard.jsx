
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Sparkles,
  CircleCheck,
  Award,
  CalendarDays,
  ArrowRight,
  Clock,
  ShieldCheck,
  GraduationCap,
  Search,
  RefreshCw,
} from "lucide-react";

import api from "../api/axios";
import "./Dashboard.css";

const getArray = (value, keys = []) => {
  if (Array.isArray(value)) return value;

  if (value && typeof value === "object") {
    for (const key of keys) {
      if (Array.isArray(value[key])) return value[key];
    }
  }

  return [];
};

function Dashboard() {
  const navigate = useNavigate();

  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let isMounted = true;

    const fetchDashboard = async () => {
      setLoading(true);
      setError("");

      try {
        const response = await api.get("dashboard/student/");

        if (isMounted) {
          setDashboardData(response.data);
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err.response?.data?.detail ||
              err.response?.data?.message ||
              "Unable to load dashboard information. Please try again."
          );
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchDashboard();

    return () => {
      isMounted = false;
    };
  }, [refreshKey]);

  const data = dashboardData || {};
  const user = data.user || {};
  const profile = data.profile || {};
  const stats = data.stats || {};
  const profileStrength = data.profile_strength || {};

  const recommendations = getArray(data.top_recommendations, [
    "recommendations",
    "results",
  ]);

  const reminders = getArray(data.reminders, [
    "reminders",
    "results",
  ]);

  const studentName =
    user.name ||
    user.full_name ||
    [user.first_name, user.last_name].filter(Boolean).join(" ") ||
    "Student";

  const formatDate = (value) => {
    if (!value) return "Date not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return String(value);
    }

    return date.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  };

  const getInitial = (name) =>
    name ? String(name).charAt(0).toUpperCase() : "S";

  const rawChecklist = profileStrength.checklist;

  const checklist = Array.isArray(rawChecklist)
    ? rawChecklist.map((item, index) => ({
        name:
          item.name ||
          item.label ||
          `Profile detail ${index + 1}`,
        complete: Boolean(
          item.complete ??
            item.completed ??
            item.is_complete
        ),
      }))
    : [
        {
          name: "Personal information",
          complete: Boolean(profile.dob),
        },
        {
          name: "Domicile state",
          complete: Boolean(profile.domicile_state),
        },
        {
          name: "Annual family income",
          complete:
            profile.family_income !== null &&
            profile.family_income !== undefined &&
            profile.family_income !== "",
        },
        {
          name: "Course details",
          complete: Boolean(profile.course),
        },
        {
          name: "Academic score",
          complete:
            profile.academic_score !== null &&
            profile.academic_score !== undefined &&
            profile.academic_score !== "",
        },
      ];

  const completedItems = checklist.filter(
    (item) => item.complete
  ).length;

  const calculatedPercentage = checklist.length
    ? Math.round((completedItems / checklist.length) * 100)
    : 0;

  const percentage = Math.min(
    100,
    Math.max(
      0,
      Number(
        profileStrength.percentage ?? calculatedPercentage
      ) || 0
    )
  );

  const eligibleCount =
    stats.eligible ??
    recommendations.filter(
      (item) => item.eligibility_status === "eligible"
    ).length;

  const dashboardStats = [
    {
      label: "Recommended",
      value: stats.recommended ?? recommendations.length,
      description: "Personalized matches",
      icon: <Sparkles />,
      color: "blue-bg",
    },
    {
      label: "Eligible",
      value: eligibleCount,
      description: "Based on your profile",
      icon: <CircleCheck />,
      color: "green-bg",
    },
    {
      label: "Needs review",
      value: stats.needs_review ?? 0,
      description: "Require further checking",
      icon: <ShieldCheck />,
      color: "purple-bg",
    },
    {
      label: "Saved",
      value: stats.saved ?? 0,
      description: "Tracked opportunities",
      icon: <Award />,
      color: "yellow-bg",
    },
    {
      label: "Upcoming deadlines",
      value: stats.upcoming_deadlines ?? 0,
      description: "Important scholarship dates",
      icon: <CalendarDays />,
      color: "purple-bg",
    },
  ];

  if (loading) {
    return (
      <div className="dashboard-content">
        <p>Loading your dashboard...</p>
      </div>
    );
  }

  return (
    <div className="dashboard-content" id="dashboard">
      {error && (
        <div className="no-results">
          <p>{error}</p>
          <button onClick={() => setRefreshKey((key) => key + 1)}>
            <RefreshCw size={16} />
            Try again
          </button>
        </div>
      )}

      <section className="welcome-section">
        <span className="welcome-date">
          {formatDate(data.today || new Date())}
        </span>

        <h1>Welcome back, {studentName}!</h1>

        <p>
          Here's what's happening with your scholarship journey.
        </p>
      </section>

      <section className="stats-grid">
        {dashboardStats.map((item) => (
          <div className="stat-card" key={item.label}>
            <div className={`stat-icon ${item.color}`}>
              {item.icon}
            </div>

            <div>
              <span>{item.label}</span>
              <h2>{item.value}</h2>
              <small>{item.description}</small>
            </div>
          </div>
        ))}
      </section>

      <section className="dashboard-columns">
        <div
          className="dashboard-card recommendations-card"
          id="recommendations"
        >
          <div className="card-heading">
            <div>
              <h3>Top recommendations</h3>
              <p>Scholarships ranked for your profile</p>
            </div>

            <button onClick={() => navigate("/recommended")}>
              View all <ArrowRight size={17} />
            </button>
          </div>

          <div className="scholarship-list">
            {recommendations.length > 0 ? (
              recommendations.map((item, index) => {
                const name =
                  item.scholarship_name ||
                  item.name ||
                  "Scholarship";

                const colors = ["blue", "green", "purple"];

                const verificationStatus =
                  item.verification_status ||
                  "Status unavailable";

                return (
                  <div
                    className="scholarship-item"
                    key={
                      item.scholarship_id ||
                      item.id ||
                      index
                    }
                  >
                    <div
                      className={`scholarship-logo ${
                        colors[index % 3]
                      }`}
                    >
                      {getInitial(name)}
                    </div>

                    <div className="scholarship-info">
                      <span className="recommend-label">
                        #{index + 1} RECOMMENDED
                      </span>

                      <h4>{name}</h4>

                      <p>
                        {item.provider_name ||
                          item.provider ||
                          "Provider not available"}
                      </p>

                      <p className="verification-status">
                        Verification: {verificationStatus}
                      </p>

                      <div className="scholarship-meta">
                        <strong>
                          {item.amount ?? "Amount not available"}
                        </strong>

                        <span>
                          <CalendarDays size={15} />
                          {formatDate(item.deadline)}
                        </span>
                      </div>
                    </div>

                    <div className="match-percentage">
                      <strong>
                        {item.match_score != null
                          ? `${item.match_score}%`
                          : item.eligibility_status === "eligible"
                          ? "Eligible"
                          : item.eligibility_status === "not_eligible"
                          ? "Not eligible"
                          : "Review"}
                      </strong>

                      <span>match</span>
                    </div>
                  </div>
                );
              })
            ) : (
              <p className="no-results">
                No recommendations available yet.
              </p>
            )}
          </div>
        </div>

        <div
          className="dashboard-card profile-card"
          id="profile"
        >
          <div className="card-heading">
            <div>
              <h3>Profile strength</h3>
              <p>More details mean better matches</p>
            </div>

            <span className="attention-badge">
              {percentage === 100 ? "Complete" : "Needs attention"}
            </span>
          </div>

          <div className="profile-progress">
            <div className="progress-circle">
              <svg viewBox="0 0 120 120">
                <circle
                  className="progress-background"
                  cx="60"
                  cy="60"
                  r="48"
                />

                <circle
                  className="progress-value"
                  cx="60"
                  cy="60"
                  r="48"
                  style={{
                    strokeDasharray: `${
                      (301.6 * percentage) / 100
                    } 301.6`,
                  }}
                />
              </svg>

              <strong>{percentage}%</strong>
            </div>

            <div>
              <h4>
                {percentage === 100
                  ? "Great work!"
                  : "Complete your profile"}
              </h4>

              <p>
                Complete your profile details to improve
                recommendation accuracy.
              </p>
            </div>
          </div>

          <div className="profile-checklist" id="eligibility">
            {checklist.map((item, index) => (
              <div key={`${item.name}-${index}`}>
                <span>
                  {item.complete ? <CircleCheck /> : <Clock />}
                  {item.name}
                </span>

                <strong
                  className={
                    item.complete
                      ? "complete-text"
                      : "incomplete-text"
                  }
                >
                  {item.complete ? "Complete" : "Incomplete"}
                </strong>
              </div>
            ))}
          </div>

          <button
            className="complete-profile-button"
            onClick={() => navigate("/profile")}
          >
            Complete my profile
          </button>
        </div>
      </section>

      <section className="dashboard-columns lower-columns">
        <div className="dashboard-card deadline-card">
          <div className="card-heading">
            <div>
              <h3>Deadline reminders</h3>
              <p>Important scholarship dates</p>
            </div>

            <button onClick={() => navigate("/saved")}>
              View saved
            </button>
          </div>

          <div className="reminder-list">
            {reminders.length > 0 ? (
              reminders.map((item, index) => {
                const dateValue =
                  item.deadline ||
                  item.scheduled_at ||
                  item.scheduled_for ||
                  item.reminder_date;

                const date = dateValue
                  ? new Date(dateValue)
                  : null;

                const validDate =
                  date && !Number.isNaN(date.getTime());

                const status = item.status || "Upcoming";

                return (
                  <div
                    className="reminder-item"
                    key={
                      item.id ||
                      item.scholarship_id ||
                      index
                    }
                  >
                    <div
                      className={`reminder-date ${
                        index % 2 === 0 ? "red" : "blue"
                      }`}
                    >
                      <strong>
                        {validDate
                          ? date.toLocaleDateString("en-IN", {
                              day: "2-digit",
                            })
                          : "--"}
                      </strong>

                      <span>
                        {validDate
                          ? date.toLocaleDateString("en-IN", {
                              month: "short",
                            })
                          : "Date"}
                      </span>
                    </div>

                    <div className="reminder-info">
                      <h4>
                        {item.scholarship_name ||
                          item.scholarship?.scholarship_name ||
                          item.name ||
                          "Scholarship"}
                      </h4>

                      <p>{formatDate(dateValue)}</p>

                      {item.reminder_days_before != null && (
                        <p>
                          {item.reminder_days_before} days before
                          deadline
                        </p>
                      )}
                    </div>

                    <span
                      className={`reminder-status ${String(
                        status
                      ).toLowerCase()}`}
                    >
                      {status}
                    </span>
                  </div>
                );
              })
            ) : (
              <p className="no-results">
                No reminders available.
              </p>
            )}
          </div>
        </div>

        <div className="dashboard-card quick-actions-card">
          <div className="card-heading">
            <div>
              <h3>Quick actions</h3>
              <p>Continue where you left off</p>
            </div>
          </div>

          <button
            className="quick-action"
            onClick={() => navigate("/explore")}
          >
            <span className="quick-icon blue-bg">
              <Search />
            </span>

            <span>
              <strong>Find scholarships</strong>
              <small>Browse verified opportunities</small>
            </span>

            <ArrowRight />
          </button>

          <button
            className="quick-action"
            onClick={() => navigate("/eligibility")}
          >
            <span className="quick-icon green-bg">
              <ShieldCheck />
            </span>

            <span>
              <strong>Check eligibility</strong>
              <small>Review profile comparisons</small>
            </span>

            <ArrowRight />
          </button>

          <button
            className="quick-action"
            onClick={() => navigate("/profile")}
          >
            <span className="quick-icon purple-bg">
              <GraduationCap />
            </span>

            <span>
              <strong>Update profile</strong>
              <small>Add your academic details</small>
            </span>

            <ArrowRight />
          </button>
        </div>
      </section>

      <footer className="dashboard-footer">
        © 2026 ScholarSpot. Helping students find opportunities.
      </footer>
    </div>
  );
}

export default Dashboard;
