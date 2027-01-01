import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import {
  X,
  CalendarDays,
  Bookmark,
  RefreshCw,
  AlertCircle,
  Trash2,
} from "lucide-react";

import api from "../api/axios";
import "./SavedScholarships.css";

// FORMAT DATE
function formatDate(value) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

// FORMAT AMOUNT
function formatAmount(value) {
  if (value === null || value === undefined || value === "") {
    return "Not available";
  }

  if (typeof value === "number") {
    return `₹${value.toLocaleString("en-IN")}`;
  }

  return String(value);
}

// GET SAVED SCHOLARSHIP ARRAY
function getSavedList(data) {
  if (Array.isArray(data)) {
    return data;
  }

  if (Array.isArray(data?.saved_scholarships)) {
    return data.saved_scholarships;
  }

  if (Array.isArray(data?.results)) {
    return data.results;
  }

  return [];
}

// MAIN COMPONENT
function SavedScholarships() {
  const [savedScholarships, setSavedScholarships] = useState([]);

  const [selectedScholarship, setSelectedScholarship] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [removingId, setRemovingId] = useState(null);

  const [refreshKey, setRefreshKey] = useState(0);

  // FETCH SAVED SCHOLARSHIPS FROM BACKEND
  useEffect(() => {
    let active = true;

    const fetchSavedScholarships = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("recommendations/saved/");

        const list = getSavedList(response.data);

        const normalizedList = list
          .map((item) => {
            const scholarship = item.scholarship || item;

            const id =
              item.scholarship_id ??
              scholarship.scholarship_id ??
              scholarship.id ??
              item.id;

            if (id === null || id === undefined) {
              return null;
            }

            const name =
              scholarship.scholarship_name ||
              scholarship.name ||
              "Scholarship";

            return {
              id,

              initial: name.charAt(0).toUpperCase(),

              name,

              provider:
                scholarship.provider_name ||
                scholarship.provider ||
                "Provider not available",

              amount: formatAmount(scholarship.amount),

              deadline: formatDate(scholarship.deadline),

              description: scholarship.description || "",

              verificationStatus:
                scholarship.verification_status ||
                "Status unavailable",

              eligibilityStatus:
                item.eligibility_status ||
                scholarship.eligibility_status ||
                "Not available",

              officialUrl:
                scholarship.official_app_url || "",
            };
          })
          .filter(Boolean);

        if (active) {
          setSavedScholarships(normalizedList);
        }
      } catch (err) {
        if (!active) return;

        setError(
          err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load saved scholarships. Please try again."
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    fetchSavedScholarships();

    return () => {
      active = false;
    };
  }, [refreshKey]);

  // REMOVE SCHOLARSHIP FROM SAVED LIST
  const removeScholarship = async (id) => {
    if (id === null || id === undefined) return;

    try {
      setRemovingId(id);
      setError("");

      await api.delete(`recommendations/saved/${id}/`);

      setSavedScholarships((previous) =>
        previous.filter((item) => item.id !== id)
      );

      setSelectedScholarship((previous) =>
        previous?.id === id ? null : previous
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to remove this scholarship. Please try again."
      );
    } finally {
      setRemovingId(null);
    }
  };

  // SEARCH SAVED SCHOLARSHIPS
  const filteredScholarships = useMemo(() => {
    const search = searchTerm.trim().toLowerCase();

    return savedScholarships.filter(
      (item) =>
        item.name.toLowerCase().includes(search) ||
        item.provider.toLowerCase().includes(search)
    );
  }, [savedScholarships, searchTerm]);

  return (
    <div className="saved-page">

      <main className="saved-content">

        {/* PAGE HEADING */}
        <div className="saved-page-heading">

          <span className="saved-eyebrow">
            YOUR SHORTLIST
          </span>

          <h1>Saved scholarships</h1>

          <p>
            Track your saved scholarship opportunities and their deadlines.
          </p>

        </div>

        {/* SEARCH */}
        <div className="saved-search">

          <input
            type="text"
            placeholder="Search saved scholarships..."
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            aria-label="Search saved scholarships"
          />

        </div>

        {/* LOADING STATE */}
        {loading && (
          <div className="saved-empty-state">

            <RefreshCw size={25} />

            <p>Loading saved scholarships...</p>

          </div>
        )}

        {/* ERROR STATE */}
        {!loading && error && (
          <div className="saved-empty-state">

            <AlertCircle size={25} />

            <p>{error}</p>

            <button
              onClick={() => setRefreshKey((key) => key + 1)}
            >
              Try again
            </button>

          </div>
        )}

        {/* SAVED SCHOLARSHIP LIST */}
        {!loading && !error && (
          <div className="saved-card-list">

            {filteredScholarships.length > 0 ? (

              filteredScholarships.map((scholarship) => (

                <div
                  className="saved-scholarship-card"
                  key={scholarship.id}
                >

                  {/* CARD HEADER */}
                  <div className="saved-card-header">

                    <div
                      className="saved-scholarship-logo"
                      style={{ backgroundColor: "#269b91" }}
                    >
                      {scholarship.initial}
                    </div>

                    <div className="saved-scholarship-info">

                      <span className="saved-status">
                        {scholarship.verificationStatus}
                      </span>

                      <h3>{scholarship.name}</h3>

                      <p>{scholarship.provider}</p>

                    </div>

                    <strong className="saved-amount">
                      {scholarship.amount}
                    </strong>

                  </div>

                  {/* SCHOLARSHIP INFORMATION */}
                  <div className="saved-date-section">

                    <div className="saved-date-item">

                      <span>Application deadline</span>

                      <strong>
                        {scholarship.deadline}
                      </strong>

                    </div>

                    <div className="saved-date-item">

                      <span>Eligibility status</span>

                      <strong>
                        {scholarship.eligibilityStatus}
                      </strong>

                    </div>

                  </div>

                  {/* REMINDER INFORMATION */}
                  <div className="saved-reminder-box">

                    <h4>Reminder information</h4>

                    <p>
                      View your scheduled reminder status in the
                      Reminders section.
                    </p>

                  </div>

                  {/* ACTION BUTTONS */}
                  <div className="saved-card-actions">

                    <button
                      className="saved-view-button"
                      onClick={() =>
                        setSelectedScholarship(scholarship)
                      }
                    >
                      View details
                    </button>

                    <button
                      className="saved-remove-button"
                      disabled={removingId === scholarship.id}
                      onClick={() =>
                        removeScholarship(scholarship.id)
                      }
                    >
                      {removingId === scholarship.id ? (
                        "Removing..."
                      ) : (
                        <>
                          <Trash2 size={15} />
                          Remove from saved
                        </>
                      )}
                    </button>

                  </div>

                </div>

              ))

            ) : (

              /* EMPTY STATE */
              <div className="saved-empty-state">

                <Bookmark size={42} />

                <h3>
                  {searchTerm
                    ? "No matching scholarships found"
                    : "No saved scholarships yet"}
                </h3>

                <p>
                  {searchTerm
                    ? "Try another scholarship name or provider."
                    : "Explore scholarships and save opportunities you are interested in."}
                </p>

                <Link to="/explore">
                  Explore Scholarships
                </Link>

              </div>

            )}

          </div>
        )}

      </main>

      {/* SCHOLARSHIP DETAILS MODAL */}
      {selectedScholarship && (

        <div
          className="saved-modal-overlay"
          onClick={() => setSelectedScholarship(null)}
        >

          <div
            className="saved-details-modal"
            onClick={(event) => event.stopPropagation()}
          >

            {/* CLOSE BUTTON */}
            <button
              className="saved-modal-close"
              onClick={() => setSelectedScholarship(null)}
              aria-label="Close"
            >
              <X size={21} />
            </button>

            <span className="saved-eyebrow">
              SCHOLARSHIP DETAILS
            </span>

            <h2>{selectedScholarship.name}</h2>

            <p className="saved-modal-provider">
              {selectedScholarship.provider}
            </p>

            <div className="saved-modal-amount">
              {selectedScholarship.amount}
            </div>

            <p>
              {selectedScholarship.description ||
                "No additional scholarship description is available."}
            </p>

            {/* DEADLINE */}
            <div className="saved-modal-info">

              <div>

                <CalendarDays size={18} />

                <span>Application deadline</span>

                <strong>
                  {selectedScholarship.deadline}
                </strong>

              </div>

            </div>

            {/* STATUS */}
            <p>
              Verification status:{" "}
              {selectedScholarship.verificationStatus}
            </p>

            <p>
              Eligibility status:{" "}
              {selectedScholarship.eligibilityStatus}
            </p>

            {/* OFFICIAL WEBSITE */}
            {selectedScholarship.officialUrl && (

              <a
                href={selectedScholarship.officialUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                Official application website
              </a>

            )}

            <button
              className="saved-view-button modal-done"
              onClick={() => setSelectedScholarship(null)}
            >
              Close details
            </button>

          </div>

        </div>

      )}

    </div>
  );
}

export default SavedScholarships;