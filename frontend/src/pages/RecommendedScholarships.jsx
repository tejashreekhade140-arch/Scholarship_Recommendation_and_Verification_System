
import { useEffect, useState } from "react";
import {
  RefreshCw,
  Bookmark,
  BookmarkCheck,
} from "lucide-react";

import api from "../api/axios";
import "./RecommendedScholarships.css";

function formatAmount(amount) {
  if (amount === null || amount === undefined || amount === "") {
    return "Not specified";
  }

  const value = Number(amount);

  if (Number.isNaN(value)) return amount;

  return `₹${value.toLocaleString("en-IN")}`;
}

function formatDate(date) {
  if (!date) return "Not specified";

  const parsed = new Date(date);

  if (Number.isNaN(parsed.getTime())) return date;

  return parsed.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function getMatchScore(scholarship) {
  const score = Number(
    scholarship.match_score ??
    scholarship.match_percentage ??
    scholarship.match ??
    0
  );

  return Math.max(0, Math.min(100, score));
}

function getStatus(score, needsReview) {
  if (needsReview) return "Potential Match";
  if (score >= 90) return "Fully Matched";
  if (score >= 75) return "Partially Matched";
  return "Potential Match";
}

function ProgressRing({ percentage }) {
  return (
    <div
      className="match-ring"
      style={{
        background: `conic-gradient(#269b70 ${percentage * 3.6}deg, #e0f0e9 ${percentage * 3.6}deg 360deg)`,
      }}
    >
      <div className="match-ring-inner">
        <strong>{percentage}%</strong>
        <span>match</span>
      </div>
    </div>
  );
}

function ScholarshipCard({
  scholarship,
  index,
  needsReview,
  onSave,
}) {
  const id = scholarship.scholarship_id ?? scholarship.id;
  const score = getMatchScore(scholarship);

  const name =
    scholarship.scholarship_name ??
    scholarship.name ??
    "Scholarship";

  const provider =
    scholarship.provider_name ??
    scholarship.provider ??
    "Provider not specified";

  const amount =
    scholarship.amount ??
    scholarship.scholarship_amount;

  const deadline =
    scholarship.deadline ??
    scholarship.application_deadline;

  const isSaved = Boolean(
    scholarship.is_saved ?? scholarship.saved
  );

  const status = getStatus(score, needsReview);

  return (
    <article className="recommended-card">

      <div className="scholarship-rank">
        <strong>#{index + 1}</strong>
        <span>RANK</span>
      </div>

      <div className="scholarship-initial">
        {name.charAt(0).toUpperCase()}
      </div>

      <div className="recommended-details">

        <span className={`match-status ${status
          .toLowerCase()
          .replaceAll(" ", "-")}`}>
          {status}
        </span>

        <h3>{name}</h3>

        <p className="scholarship-organization">
          {provider}
        </p>

        <div className="scholarship-meta">

          <div>
            <strong>{formatAmount(amount)}</strong>
            <span>Scholarship amount</span>
          </div>

          <div>
            <strong>{formatDate(deadline)}</strong>
            <span>Application deadline</span>
          </div>

        </div>

        <button
          className="recommend-save-btn"
          onClick={() => onSave(id, isSaved)}
          type="button"
        >
          {isSaved ? <BookmarkCheck size={16} /> : <Bookmark size={16} />}
          {isSaved ? "Saved" : "Save"}
        </button>

      </div>

      <div className="match-ring-wrapper">
        <ProgressRing percentage={score} />
      </div>

    </article>
  );
}

export default function RecommendedScholarships() {
  const [scholarships, setScholarships] = useState([]);
  const [reviewScholarships, setReviewScholarships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchRecommendations = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("recommendations/");

      const data = response.data;

      setScholarships(
        Array.isArray(data.recommendations)
          ? data.recommendations
          : []
      );

      setReviewScholarships(
        Array.isArray(data.needs_review)
          ? data.needs_review
          : []
      );

    } catch (err) {
      console.error("Recommendations error:", err);
      setError(
        err.response?.data?.detail ||
        "Unable to load recommended scholarships."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecommendations();
  }, []);

  const handleSave = async (id, isSaved) => {
    if (!id) return;

    try {
      if (isSaved) {
        await api.delete(`recommendations/saved/${id}/`);
      } else {
        await api.post(`recommendations/saved/${id}/`);
      }

      await fetchRecommendations();

    } catch (err) {
      console.error("Save scholarship error:", err);
      setError(
        err.response?.data?.detail ||
        "Unable to update saved scholarship."
      );
    }
  };

  const allScholarships = [
    ...scholarships.map((item) => ({
      ...item,
      needsReview: false,
    })),
    ...reviewScholarships.map((item) => ({
      ...item,
      needsReview: true,
    })),
  ];

  if (loading) {
    return (
      <div className="recommended-page">
        <p className="recommend-loading">
          Loading recommended scholarships...
        </p>
      </div>
    );
  }

  return (
    <div className="recommended-page">

      <div className="recommended-content">

        <div className="recommended-heading">
          <div>
            <h1>Recommended Scholarships</h1>
            <p>
              Match percentages indicate profile alignment,
              not a guarantee of scholarship approval.
            </p>
          </div>

          <button
            className="refresh-recommendations"
            onClick={fetchRecommendations}
            type="button"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {error && (
          <p className="recommend-error">{error}</p>
        )}

        {allScholarships.length > 0 ? (
          <div className="recommended-list">

            {allScholarships.map((scholarship, index) => (
              <ScholarshipCard
                key={
                  scholarship.scholarship_id ??
                  scholarship.id ??
                  index
                }
                scholarship={scholarship}
                index={index}
                needsReview={scholarship.needsReview}
                onSave={handleSave}
              />
            ))}

          </div>
        ) : (
          <div className="no-results">
            No recommended scholarships found.
          </div>
        )}

      </div>
    </div>
  );
}
