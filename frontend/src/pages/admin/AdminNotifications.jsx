
import { useCallback, useEffect, useState } from "react";

import {
  Bell,
  Mail,
  CalendarDays,
  CheckCircle2,
  Clock,
  AlertCircle,
  Search,
  RefreshCw,
} from "lucide-react";

import api from "../../api/axios";
import "./AdminNotifications.css";

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function getText(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  if (typeof value === "object") {
    return (
      value.name ||
      value.full_name ||
      value.email ||
      value.scholarship_name ||
      "—"
    );
  }

  return String(value);
}

function AdminNotifications() {
  const [reminders, setReminders] = useState([]);
  const [stats, setStats] = useState({
    total: 0,
    pending: 0,
    sent: 0,
    failed: 0,
    cancelled: 0,
    expired: 0,
  });

  const [schedule, setSchedule] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [filterStatus, setFilterStatus] = useState("all");

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const fetchNotifications = useCallback(async (showRefresh = false) => {
    try {
      if (showRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      const response = await api.get("admin/notifications/", {
        params: {
          search: searchTerm,
          status: filterStatus,
          page,
          page_size: 10,
        },
      });

      const data = response.data || {};

      // Reminder history
      const reminderRows = Array.isArray(data.results)
        ? data.results
        : Array.isArray(data.reminders)
        ? data.reminders
        : [];

      setReminders(reminderRows);

      // Statistics returned by the backend
      setStats({
        total: data.stats?.total ?? 0,
        pending: data.stats?.pending ?? 0,
        sent: data.stats?.sent ?? 0,
        failed: data.stats?.failed ?? 0,
        cancelled: data.stats?.cancelled ?? 0,
        expired: data.stats?.expired ?? 0,
      });

      // Actual reminder schedule returned by the backend
      setSchedule(data.schedule || null);

      // Pagination
      const totalRecords = data.count ?? reminderRows.length;
      setTotalPages(Math.max(1, Math.ceil(totalRecords / 10)));
    } catch (err) {
      console.error("Error fetching admin notifications:", err);

      setReminders([]);
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load notifications. Please check the API connection."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [searchTerm, filterStatus, page]);

  useEffect(() => {
    fetchNotifications();
  }, [fetchNotifications]);

  const handleSearch = (value) => {
    setSearchTerm(value);
    setPage(1);
  };

  const handleStatusChange = (value) => {
    setFilterStatus(value);
    setPage(1);
  };

  const getReminderLabel = (item) => {
    const days =
      item.reminder_days_before ??
      item.reminder ??
      null;

    if (days === null) return "—";

    if (typeof days === "string" && days.toLowerCase().includes("day")) {
      return days;
    }

    return `${days} Days Before`;
  };

  const getMethod = (item) => {
    return getText(item.method || item.delivery_method);
  };

  const getStatus = (item) => {
    return String(
      item.reminder_status || item.status || "pending"
    ).toLowerCase();
  };

  const getStatusLabel = (status) => {
    const labels = {
      pending: "Pending",
      scheduled: "Scheduled",
      sent: "Sent",
      failed: "Failed",
      cancelled: "Cancelled",
      expired: "Expired",
    };

    return labels[status] || status;
  };

  return (
    <div className="admin-notifications-page">

      {/* Page Header */}

      <div className="admin-notifications-header">
        <div>
          <span className="admin-notifications-eyebrow">
            COMMUNICATION MANAGEMENT
          </span>

          <h1>Notifications & Reminders</h1>

          <p>
            Monitor scholarship deadline reminders and delivery status.
          </p>
        </div>

        <button
          className="reminder-settings-btn"
          onClick={() => fetchNotifications(true)}
          disabled={refreshing}
        >
          <RefreshCw size={17} />
          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {/* Statistics */}

      <div className="reminder-stats-grid">

        <div className="reminder-stat-card">
          <div className="reminder-stat-icon blue">
            <Bell size={21} />
          </div>

          <div>
            <p>Total Reminders</p>
            <h2>{stats.total}</h2>
          </div>
        </div>

        <div className="reminder-stat-card">
          <div className="reminder-stat-icon green">
            <CheckCircle2 size={21} />
          </div>

          <div>
            <p>Sent</p>
            <h2>{stats.sent}</h2>
          </div>
        </div>

        <div className="reminder-stat-card">
          <div className="reminder-stat-icon orange">
            <Clock size={21} />
          </div>

          <div>
            <p>Pending</p>
            <h2>{stats.pending}</h2>
          </div>
        </div>

        <div className="reminder-stat-card">
          <div className="reminder-stat-icon red">
            <AlertCircle size={21} />
          </div>

          <div>
            <p>Failed</p>
            <h2>{stats.failed}</h2>
          </div>
        </div>

      </div>

      {/* Automatic Reminder Schedule */}

      <div className="reminder-schedule-card">

        <div className="reminder-section-heading">
          <div>
            <h2>Automatic Reminder Schedule</h2>
            <p>
              Reminder schedule configured by the system.
            </p>
          </div>

          <CalendarDays size={23} />
        </div>

        <div className="reminder-intervals">

          {schedule?.days_before?.length > 0 ? (
            schedule.days_before.map((days, index) => (
              <div className="reminder-interval" key={`${days}-${index}`}>
                <h3>{days} Days</h3>

                <p>
                  {index === 0
                    ? "First reminder"
                    : index === schedule.days_before.length - 1
                    ? "Final reminder"
                    : "Upcoming reminder"}
                </p>

                <span>Configured</span>
              </div>
            ))
          ) : (
            <div className="reminder-interval">
              <h3>Schedule unavailable</h3>
              <p>No schedule information was returned.</p>
              <span>Not available</span>
            </div>
          )}

        </div>

        {schedule && (
          <p className="reminder-schedule-note">
            Delivery method: {getText(schedule.delivery_method)}
            {" | "}
            Website notifications:{" "}
            {schedule.dashboard_available ? "Available" : "Not available"}
          </p>
        )}

      </div>

      {/* Reminder History */}

      <div className="reminder-history-card">

        <div className="reminder-history-header">
          <div>
            <h2>Reminder History</h2>
            <p>
              View and monitor actual scholarship reminder activity.
            </p>
          </div>
        </div>

        {/* Search and Filter */}

        <div className="reminder-filters">

          <div className="reminder-search">
            <Search size={18} />

            <input
              type="text"
              placeholder="Search student or scholarship..."
              value={searchTerm}
              onChange={(e) => handleSearch(e.target.value)}
            />
          </div>

          <select
            value={filterStatus}
            onChange={(e) => handleStatusChange(e.target.value)}
          >
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="sent">Sent</option>
            <option value="failed">Failed</option>
            <option value="cancelled">Cancelled</option>
            <option value="expired">Expired</option>
          </select>

        </div>

        {/* Reminder Table */}

        <div className="reminder-table-wrapper">

          <table className="reminder-table">

            <thead>
              <tr>
                <th>Student</th>
                <th>Scholarship</th>
                <th>Deadline</th>
                <th>Reminder</th>
                <th>Method</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {loading ? (
                <tr>
                  <td colSpan="6" className="reminder-empty">
                    Loading notifications...
                  </td>
                </tr>
              ) : error ? (
                <tr>
                  <td colSpan="6" className="reminder-empty">
                    {error}
                  </td>
                </tr>
              ) : reminders.length > 0 ? (
                reminders.map((item) => {
                  const status = getStatus(item);
                  const method = getMethod(item);

                  return (
                    <tr key={item.id}>

                      <td className="reminder-student">
                        {getText(item.student)}
                      </td>

                      <td>
                        {getText(item.scholarship)}
                      </td>

                      <td>
                        {formatDate(item.deadline)}
                      </td>

                      <td>
                        {getReminderLabel(item)}
                      </td>

                      <td>
                        <span className="reminder-method">
                          {method.toLowerCase() === "email" ? (
                            <Mail size={15} />
                          ) : (
                            <Bell size={15} />
                          )}

                          {method}
                        </span>
                      </td>

                      <td>
                        <span
                          className={`reminder-status ${status}`}
                        >
                          {getStatusLabel(status)}
                        </span>
                      </td>

                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan="6" className="reminder-empty">
                    No reminders found.
                  </td>
                </tr>
              )}

            </tbody>

          </table>

        </div>

        {/* Pagination */}

        {!loading && !error && totalPages > 1 && (
          <div className="reminder-pagination">

            <button
              onClick={() => setPage((previous) => Math.max(1, previous - 1))}
              disabled={page === 1}
            >
              Previous
            </button>

            <span>
              Page {page} of {totalPages}
            </span>

            <button
              onClick={() =>
                setPage((previous) => Math.min(totalPages, previous + 1))
              }
              disabled={page === totalPages}
            >
              Next
            </button>

          </div>
        )}

      </div>

    </div>
  );
}

export default AdminNotifications;
