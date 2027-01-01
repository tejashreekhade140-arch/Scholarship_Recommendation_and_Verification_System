
import { useEffect, useState, useCallback } from "react";

import {
  Bell,
  CalendarDays,
  Clock,
  GraduationCap,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import api from "../api/axios";
import "./Reminders.css";

function formatDate(value) {
  if (!value) return "Date not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return String(value);

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatDateTime(value) {
  if (!value) return "Date not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return String(value);

  return date.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getReminderList(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.reminders)) return data.reminders;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

function formatStatus(value) {
  if (!value) return "Pending";

  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function Reminders() {
  const [reminders, setReminders] = useState([]);
  const [totalReminders, setTotalReminders] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchReminders = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("reminders/");
      const data = response.data;

      const reminderList = getReminderList(data);

      setReminders(reminderList);

      setTotalReminders(
        Number.isFinite(Number(data?.total_reminders))
          ? Number(data.total_reminders)
          : reminderList.length
      );

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load reminders. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchReminders();
  }, [fetchReminders]);

  return (
    <div className="reminders-page">

      {/* Heading */}

      <div className="reminders-header">

        <div>
          <span className="reminders-eyebrow">
            STAY UPDATED
          </span>

          <h1>My Reminders</h1>

          <p>
            Keep track of important scholarship deadlines.
          </p>
        </div>

        <div className="reminders-header-icon">
          <Bell size={27} />
        </div>

      </div>

      {/* Total reminders */}

      <div className="reminders-summary">

        <div className="reminders-summary-icon">
          <Bell size={25} />
        </div>

        <div>
          <h2>{totalReminders}</h2>
          <p>Total reminders</p>
        </div>

      </div>

      {/* Loading */}

      {loading ? (

        <div className="reminders-message">
          <RefreshCw
            className="reminders-spinner"
            size={25}
          />
          <p>Loading your reminders...</p>
        </div>

      ) : error ? (

        <div className="reminders-message reminders-error">
          <AlertCircle size={25} />
          <p>{error}</p>

          <button onClick={fetchReminders}>
            Try Again
          </button>
        </div>

      ) : reminders.length === 0 ? (

        <div className="reminders-empty">
          <Bell size={38} />
          <h3>No reminders yet</h3>
          <p>
            Your scholarship deadline reminders will appear here
            when they are available.
          </p>
        </div>

      ) : (

        <div className="reminders-list">

          {reminders.map((reminder, index) => {

            const scholarship =
              reminder.scholarship || reminder;

            const scholarshipName =
              reminder.scholarship_name ||
              scholarship.scholarship_name ||
              scholarship.name ||
              reminder.title ||
              "Scholarship reminder";

            const provider =
              reminder.provider_name ||
              scholarship.provider_name ||
              scholarship.provider ||
              "";

            const reminderDate =
              reminder.scheduled_at ||
              reminder.reminder_date ||
              reminder.scheduled_for ||
              reminder.remind_at ||
              reminder.date;

            const deadline =
              reminder.deadline ||
              scholarship.deadline;

            const status =
              reminder.status ||
              reminder.reminder_status ||
              "Pending";

            const daysBefore =
              reminder.reminder_days_before;

            const reminderId =
              reminder.reminder_id ??
              reminder.id ??
              `${scholarshipName}-${index}`;

            const message =
              reminder.message ||
              reminder.description ||
              "";

            return (

              <div
                className="reminder-card"
                key={reminderId}
              >

                <div className="reminder-card-icon">
                  <GraduationCap size={27} />
                </div>

                <div className="reminder-card-content">

                  {/* Title and Status */}

                  <div className="reminder-card-top">

                    <div className="reminder-title-group">

                      <h3>{scholarshipName}</h3>

                      {provider && (
                        <p>{provider}</p>
                      )}

                    </div>

                    <span
                      className={`reminder-status ${
                        String(status)
                          .toLowerCase()
                          .replaceAll("_", "-")
                      }`}
                    >
                      {formatStatus(status)}
                    </span>

                  </div>

                  {/* Dates */}

                  <div className="reminder-details">

                    <span>
                      <CalendarDays size={18} />
                      Reminder: {formatDateTime(reminderDate)}
                    </span>

                    <span>
                      <Clock size={18} />
                      Deadline: {formatDate(deadline)}
                    </span>

                  </div>

                  {/* Timing */}

                  {daysBefore !== undefined &&
                    daysBefore !== null && (

                      <p className="reminder-extra">
                        Reminder timing: {daysBefore} days before
                        the deadline
                      </p>

                    )}

                  {/* Message */}

                  {message && (

                    <p className="reminder-message">
                      {message}
                    </p>

                  )}

                </div>

              </div>

            );

          })}

        </div>

      )}

    </div>
  );
}

export default Reminders;
