
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Search,
  CalendarDays,
  Bookmark,
  SlidersHorizontal,
  ChevronDown,
  RefreshCw,
} from "lucide-react";

import api from "../api/axios";
import "./ExploreScholarships.css";

const scholarshipColors = [
  "blue",
  "green",
  "purple",
  "orange",
  "slate",
];

// Handles normal arrays and paginated API responses.
const getArray = (value, possibleKeys = []) => {
  if (Array.isArray(value)) return value;

  if (value && typeof value === "object") {
    for (const key of possibleKeys) {
      if (Array.isArray(value[key])) {
        return value[key];
      }
    }
  }

  return [];
};

// Gets the scholarship ID from different supported response shapes.
const getScholarshipId = (item) => {
  return (
    item?.scholarship_id ??
    item?.scholarship?.scholarship_id ??
    item?.scholarship?.id ??
    item?.id ??
    null
  );
};

// Makes status values consistent for display and filtering.
const formatStatus = (value) => {
  const normalized = String(value || "").trim().toLowerCase();

  if (normalized === "active") return "Active";
  if (normalized === "closing soon") return "Closing Soon";
  if (normalized === "closed" || normalized === "expired") {
    return "Closed";
  }

  return value || "Unknown";
};

function ExploreScholarships() {
  const navigate = useNavigate();

  // Scholarship data.
  const [scholarships, setScholarships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  // Search.
  const [searchTerm, setSearchTerm] = useState("");

  // Filters.
  const [category, setCategory] = useState("All categories");
  const [incomeLimit, setIncomeLimit] = useState("Any income limit");
  const [status, setStatus] = useState("All statuses");

  // Saved scholarship IDs.
  const [savedIds, setSavedIds] = useState([]);
  const [savingId, setSavingId] = useState(null);
  const [actionError, setActionError] = useState("");

  // Fetch scholarships and saved scholarships.
  useEffect(() => {
    let isMounted = true;

    const fetchData = async () => {
      setLoading(true);
      setError("");
      setActionError("");

      try {
        const scholarshipResponse = await api.get("scholarships/");

        const scholarshipData = getArray(
          scholarshipResponse.data,
          ["results", "scholarships"]
        );

        const formattedScholarships = scholarshipData
          .map((item, index) => {
            const id = getScholarshipId(item);

            return {
              id,

              initial:
                item.scholarship_name
                  ?.charAt(0)
                  ?.toUpperCase() || "S",

              category:
                item.applicable_category || "General",

              name:
                item.scholarship_name || "Scholarship",

              provider:
                item.provider_name || "Provider not specified",

              amount:
                item.amount ?? "Not specified",

              course:
                item.eligible_course || "Not specified",

              deadline:
                item.deadline || null,

              status:
                formatStatus(item.scholarship_status),

              verificationStatus:
                item.verification_status || "Status unavailable",

              income:
                item.income_limit === null ||
                item.income_limit === undefined ||
                item.income_limit === ""
                  ? null
                  : Number(item.income_limit),

              color:
                scholarshipColors[
                  index % scholarshipColors.length
                ],

              description:
                item.description || "",
            };
          })
          .filter((item) => item.id !== null);

        if (isMounted) {
          setScholarships(formattedScholarships);
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err.response?.data?.detail ||
              err.response?.data?.message ||
              "Unable to load scholarships. Please try again."
          );
        }
      }

      // Fetch saved scholarships separately.
      // A saved-list error should not hide the scholarship list.
      try {
        const savedResponse = await api.get(
          "recommendations/saved/"
        );

        const savedData = getArray(
          savedResponse.data,
          ["saved_scholarships", "results"]
        );

        if (isMounted) {
          const ids = savedData
            .map(getScholarshipId)
            .filter(
              (id) => id !== null && id !== undefined
            )
            .map(String);

          setSavedIds(ids);
        }
      } catch (err) {
        if (isMounted) {
          setActionError(
            err.response?.data?.detail ||
              err.response?.data?.message ||
              "Unable to load your saved scholarships."
          );
        }
      }

      if (isMounted) {
        setLoading(false);
      }
    };

    fetchData();

    return () => {
      isMounted = false;
    };
  }, [refreshKey]);

  // Search and filter scholarships.
  const filteredScholarships = useMemo(() => {
    return scholarships.filter((item) => {
      const search = searchTerm.toLowerCase().trim();

      const matchesSearch =
        item.name.toLowerCase().includes(search) ||
        item.provider.toLowerCase().includes(search) ||
        item.category.toLowerCase().includes(search);

      const matchesCategory =
        category === "All categories" ||
        item.category.toLowerCase() === category.toLowerCase();

      const matchesIncome =
        incomeLimit === "Any income limit" ||
        (
          item.income !== null &&
          Number.isFinite(item.income) &&
          item.income <= Number(incomeLimit)
        );

      const matchesStatus =
        status === "All statuses" ||
        item.status.toLowerCase() === status.toLowerCase();

      return (
        matchesSearch &&
        matchesCategory &&
        matchesIncome &&
        matchesStatus
      );
    });
  }, [
    scholarships,
    searchTerm,
    category,
    incomeLimit,
    status,
  ]);

  // Save or remove scholarship through backend.
  const toggleSave = async (id) => {
    if (savingId !== null || id === null || id === undefined) {
      return;
    }

    const normalizedId = String(id);
    const alreadySaved = savedIds.includes(normalizedId);

    setSavingId(normalizedId);
    setActionError("");

    try {
      if (alreadySaved) {
        await api.delete(
          `recommendations/saved/${id}/`
        );

        setSavedIds((previous) =>
          previous.filter(
            (savedId) => savedId !== normalizedId
          )
        );
      } else {
        await api.post(
          `recommendations/saved/${id}/`
        );

        setSavedIds((previous) =>
          previous.includes(normalizedId)
            ? previous
            : [...previous, normalizedId]
        );
      }

      window.dispatchEvent(
        new Event("scholarshipSavedUpdated")
      );
    } catch (err) {
      setActionError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to update saved scholarship. Please try again."
      );
    } finally {
      setSavingId(null);
    }
  };

  // Clear filters.
  const clearFilters = () => {
    setSearchTerm("");
    setCategory("All categories");
    setIncomeLimit("Any income limit");
    setStatus("All statuses");
  };

  // View scholarship details.
  const handleViewDetails = (scholarship) => {
    navigate(`/scholarship/${scholarship.id}`);
  };

  // Format deadline.
  const formatDate = (value) => {
    if (!value) return "Not specified";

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

  // Verification status styling.
  const getVerificationClass = (value) => {
    const normalized = String(value).toLowerCase();

    if (normalized === "verified") return "status-active";
    if (normalized === "rejected") return "status-closed";

    return "status-closing";
  };

  return (
    <div className="explore-page">
      <div className="explore-content">

        {/* PAGE HEADING */}

        <section className="explore-heading">
          <span>DISCOVER OPPORTUNITIES</span>

          <h1>Explore scholarships</h1>

          <p>
            Discover financial support opportunities
            that match your academic journey.
          </p>
        </section>

        {/* SEARCH */}

        <section className="scholarship-search-section">
          <div className="scholarship-search-box">
            <Search size={21} />

            <input
              type="text"
              placeholder="Search by scholarship or provider..."
              value={searchTerm}
              onChange={(e) =>
                setSearchTerm(e.target.value)
              }
            />

            <button
              className="search-submit"
              onClick={() => {
                document
                  .querySelector(".scholarship-grid")
                  ?.scrollIntoView({
                    behavior: "smooth",
                    block: "start",
                  });
              }}
            >
              Search
            </button>
          </div>
        </section>

        {/* FILTERS */}

        <section className="scholarship-filters">
          <div className="filter-select">
            <SlidersHorizontal size={15} />

            <select
              value={category}
              onChange={(e) =>
                setCategory(e.target.value)
              }
            >
              <option value="All categories">
                All categories
              </option>
              <option value="General">General</option>
              <option value="EWS">EWS</option>
              <option value="OBC">OBC</option>
              <option value="Women">Women</option>
            </select>

            <ChevronDown size={15} />
          </div>

          <div className="filter-select">
            <select
              value={incomeLimit}
              onChange={(e) =>
                setIncomeLimit(e.target.value)
              }
            >
              <option value="Any income limit">
                Any income limit
              </option>
              <option value="250000">
                Up to ₹2.5 lakh
              </option>
              <option value="400000">
                Up to ₹4 lakh
              </option>
              <option value="800000">
                Up to ₹8 lakh
              </option>
              <option value="2500000">
                Up to ₹25 lakh
              </option>
            </select>

            <ChevronDown size={15} />
          </div>

          <div className="filter-select">
            <select
              value={status}
              onChange={(e) =>
                setStatus(e.target.value)
              }
            >
              <option value="All statuses">
                All statuses
              </option>
              <option value="Active">Active</option>
              <option value="Closing Soon">
                Closing Soon
              </option>
              <option value="Closed">Closed</option>
            </select>

            <ChevronDown size={15} />
          </div>

          <button
            className="clear-filter-btn"
            onClick={clearFilters}
          >
            Clear filters
          </button>
        </section>

        {/* RESULTS HEADER */}

        <div className="results-heading">
          <p>
            <strong>
              {loading
                ? "Loading..."
                : filteredScholarships.length}
              {!loading && " scholarships"}
            </strong>{" "}
            {!loading && "found"}
          </p>

          <span>
            Explore available scholarship opportunities.
          </span>
        </div>

        {/* ACTION ERROR */}

        {actionError && (
          <div className="empty-scholarships">
            <p>{actionError}</p>
          </div>
        )}

        {/* LOADING */}

        {loading && (
          <div className="empty-scholarships">
            <p>Loading scholarships...</p>
          </div>
        )}

        {/* FETCH ERROR */}

        {!loading && error && (
          <div className="empty-scholarships">
            <h3>Unable to load scholarships</h3>

            <p>{error}</p>

            <button
              onClick={() =>
                setRefreshKey((key) => key + 1)
              }
            >
              <RefreshCw size={16} />
              Try again
            </button>
          </div>
        )}

        {/* SCHOLARSHIP CARDS */}

        {!loading && !error && (
          <section className="scholarship-grid">
            {filteredScholarships.map((item) => {
              const isSaved = savedIds.includes(
                String(item.id)
              );

              return (
                <article
                  className="scholarship-card"
                  key={item.id}
                >
                  <div className="scholarship-card-top">
                    <div
                      className={`scholarship-initial ${item.color}`}
                    >
                      {item.initial}
                    </div>

                    <span
                      className={`status-badge ${
                        item.status === "Active"
                          ? "status-active"
                          : item.status === "Closing Soon"
                          ? "status-closing"
                          : "status-closed"
                      }`}
                    >
                      {item.status}
                    </span>
                  </div>

                  <div className="scholarship-card-info">
                    <span className="scholarship-category">
                      {item.category}
                    </span>

                    <h2>{item.name}</h2>

                    <p className="scholarship-provider">
                      {item.provider}
                    </p>

                    <span
                      className={`status-badge ${getVerificationClass(
                        item.verificationStatus
                      )}`}
                    >
                      Verification: {item.verificationStatus}
                    </span>
                  </div>

                  <div className="scholarship-details-row">
                    <div>
                      <span>Scholarship amount</span>
                      <strong>{item.amount}</strong>
                    </div>

                    <div>
                      <span>Eligible course</span>
                      <strong>{item.course}</strong>
                    </div>
                  </div>

                  <div className="scholarship-deadline">
                    <CalendarDays size={19} />

                    <span>
                      Apply by{" "}
                      <strong>
                        {formatDate(item.deadline)}
                      </strong>
                    </span>
                  </div>

                  {/* CARD ACTIONS */}

                  <div className="scholarship-card-actions">
                    <button
                      className="view-details-btn"
                      onClick={() =>
                        handleViewDetails(item)
                      }
                    >
                      View details
                    </button>

                    <button
                      className={`save-scholarship-btn ${
                        isSaved ? "saved" : ""
                      }`}
                      onClick={() => toggleSave(item.id)}
                      disabled={savingId === String(item.id)}
                    >
                      <Bookmark size={15} />

                      {savingId === String(item.id)
                        ? "Please wait..."
                        : isSaved
                        ? "Saved · Remove"
                        : "Save scholarship"}
                    </button>
                  </div>
                </article>
              );
            })}
          </section>
        )}

        {/* EMPTY RESULTS */}

        {!loading &&
          !error &&
          filteredScholarships.length === 0 && (
            <div className="empty-scholarships">
              <Search size={35} />

              <h3>No scholarships found</h3>

              <p>
                Try changing your search or clearing the filters.
              </p>

              <button onClick={clearFilters}>
                Clear all filters
              </button>
            </div>
          )}

        {/* FOOTER */}

        <footer className="explore-footer">
          © 2026 ScholarSpot. Discover Opportunities.
          Secure Your Future.
        </footer>
      </div>
    </div>
  );
}

export default ExploreScholarships;
