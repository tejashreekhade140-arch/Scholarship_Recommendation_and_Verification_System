
import { useEffect, useMemo, useState } from "react";
import {
  Search,
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Clock3,
  FileText,
  ExternalLink,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import api from "../api/axios";
import "./EligibilityAnalysis.css";

function getArray(data, keys = []) {
  if (Array.isArray(data)) return data;

  for (const key of keys) {
    if (Array.isArray(data?.[key])) {
      return data[key];
    }
  }

  return [];
}

function formatAmount(value) {
  if (value === null || value === undefined || value === "") {
    return "Not specified";
  }

  if (typeof value === "number") {
    return `₹${value.toLocaleString("en-IN")}`;
  }

  return String(value);
}

function formatDate(value) {
  if (!value) return "Not specified";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatStatus(value) {
  if (!value) return "Status unavailable";

  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function getEligibilityClass(status) {
  switch (String(status || "").toLowerCase()) {
    case "eligible":
    case "pass":
      return "status-eligible";

    case "not_eligible":
    case "fail":
      return "status-review";

    default:
      return "status-review";
  }
}

function getCheckClass(result) {
  switch (String(result || "").toLowerCase()) {
    case "pass":
      return "passed";

    case "fail":
      return "failed";

    default:
      return "unknown";
  }
}

// CALCULATE MATCH PERCENTAGE FROM ELIGIBILITY CHECKS
function calculateMatchScore(checks) {
  if (!Array.isArray(checks) || checks.length === 0) {
    return null;
  }

  const passed = checks.filter(
    (item) =>
      String(item.result || "").toLowerCase() === "pass"
  ).length;

  return Math.round((passed / checks.length) * 100);
}

function EligibilityAnalysis() {
  const [scholarships, setScholarships] = useState([]);
  const [selectedScholarship, setSelectedScholarship] = useState(null);

  const [selectedDetails, setSelectedDetails] = useState(null);
  const [selectedAnalysis, setSelectedAnalysis] = useState(null);
  const [documents, setDocuments] = useState([]);

  const [searchTerm, setSearchTerm] = useState("");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);

  const [error, setError] = useState("");
  const [detailError, setDetailError] = useState("");

  const [refreshKey, setRefreshKey] = useState(0);

  // FETCH SCHOLARSHIPS AND THEIR ELIGIBILITY SCORES
  useEffect(() => {
    let active = true;

    const fetchScholarships = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("scholarships/");

        const scholarshipList = getArray(response.data, [
          "scholarships",
          "results",
        ]);

        const normalizedList = scholarshipList
          .map((item) => {
            const id =
              item.scholarship_id ??
              item.id;

            if (id === null || id === undefined) {
              return null;
            }

            const name =
              item.scholarship_name ||
              item.name ||
              "Scholarship";

            return {
              ...item,
              id,
              scholarship_id: id,
              name,

              provider:
                item.provider_name ||
                item.provider ||
                "Provider not available",

              amount: formatAmount(item.amount),
              deadline: formatDate(item.deadline),

              matchScore: null,

              eligibilityStatus:
                item.eligibility_status || "needs_review",

              verificationStatus:
                item.verification_status ||
                "Status unavailable",

              initial: name.charAt(0).toUpperCase(),
            };
          })
          .filter(Boolean);

        // FETCH ELIGIBILITY CHECKS FOR EVERY SCHOLARSHIP
        const scoreResults = await Promise.allSettled(
          normalizedList.map(async (scholarship) => {
            const eligibilityResponse = await api.get(
              `eligibility/${scholarship.scholarship_id}/`
            );

            const eligibilityData =
              eligibilityResponse.data?.eligibility ||
              eligibilityResponse.data;

            const checks = getArray(eligibilityData, [
              "checks",
            ]);

            return {
              ...scholarship,
              matchScore: calculateMatchScore(checks),

              eligibilityStatus:
                eligibilityData?.status ||
                scholarship.eligibilityStatus,
            };
          })
        );

        if (!active) return;

        const updatedScholarships = scoreResults.map(
          (result, index) => {
            if (result.status === "fulfilled") {
              return result.value;
            }

            return normalizedList[index];
          }
        );

        updatedScholarships.sort((a, b) => {
          return (
            Number(b.matchScore ?? -1) -
            Number(a.matchScore ?? -1)
          );
        });

        setScholarships(updatedScholarships);
      } catch (err) {
        if (!active) return;

        setError(
          err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load available scholarships."
        );
      } finally {
        if (active) setLoading(false);
      }
    };

    fetchScholarships();

    return () => {
      active = false;
    };
  }, [refreshKey]);

  // FETCH SELECTED SCHOLARSHIP ELIGIBILITY AND DETAILS
  useEffect(() => {
    if (!selectedScholarship?.scholarship_id) return;

    let active = true;

    const fetchSelectedAnalysis = async () => {
      const id = selectedScholarship.scholarship_id;

      try {
        setDetailLoading(true);
        setDetailError("");

        setSelectedAnalysis(null);
        setSelectedDetails(null);
        setDocuments([]);

        const results = await Promise.allSettled([
          api.get(`eligibility/${id}/`),
          api.get(`scholarships/${id}/`),
          api.get(`scholarships/${id}/documents/`),
        ]);

        if (!active) return;

        const eligibilityResult = results[0];
        const detailsResult = results[1];
        const documentsResult = results[2];

        if (eligibilityResult.status === "rejected") {
          throw eligibilityResult.reason;
        }

        const eligibilityData =
          eligibilityResult.value.data?.eligibility ||
          eligibilityResult.value.data;

        if (
          !eligibilityData ||
          typeof eligibilityData !== "object"
        ) {
          throw new Error(
            "Invalid eligibility information received."
          );
        }

        const eligibilityChecks = getArray(
          eligibilityData,
          ["checks"]
        );

        setSelectedAnalysis({
          status:
            eligibilityData.status || "needs_review",

          checks: eligibilityChecks,

          matchScore: calculateMatchScore(
            eligibilityChecks
          ),
        });

        // SCHOLARSHIP DETAILS
        if (detailsResult.status === "fulfilled") {
          const detailsData =
            detailsResult.value.data?.scholarship ||
            detailsResult.value.data;

          setSelectedDetails(detailsData);
        }

        // REQUIRED DOCUMENTS
        if (documentsResult.status === "fulfilled") {
          const documentData = documentsResult.value.data;

          setDocuments(
            getArray(documentData, [
              "documents",
              "results",
            ])
          );
        }
      } catch (err) {
        if (!active) return;

        setDetailError(
          err.response?.data?.detail ||
          err.response?.data?.message ||
          err.message ||
          "Unable to load eligibility analysis."
        );
      } finally {
        if (active) setDetailLoading(false);
      }
    };

    fetchSelectedAnalysis();

    return () => {
      active = false;
    };
  }, [selectedScholarship]);

  // SEARCH AVAILABLE SCHOLARSHIPS
  const filteredScholarships = useMemo(() => {
    const search = searchTerm.trim().toLowerCase();

    return scholarships.filter((item) =>
      `${item.name} ${item.provider}`
        .toLowerCase()
        .includes(search)
    );
  }, [scholarships, searchTerm]);

  // CLOSE ELIGIBILITY DETAILS
  const closeAnalysis = () => {
    setSelectedScholarship(null);
    setSelectedAnalysis(null);
    setSelectedDetails(null);
    setDocuments([]);
    setDetailError("");
  };

  // SELECTED SCHOLARSHIP INFORMATION
  const scholarshipName =
    selectedDetails?.scholarship_name ||
    selectedDetails?.name ||
    selectedScholarship?.name ||
    "Scholarship";

  const scholarshipProvider =
    selectedDetails?.provider_name ||
    selectedDetails?.provider ||
    selectedScholarship?.provider ||
    "Provider not available";

  const scholarshipAmount = formatAmount(
    selectedDetails?.amount ??
    selectedScholarship?.amount
  );

  const scholarshipDeadline = formatDate(
    selectedDetails?.deadline ??
    selectedScholarship?.deadline
  );

  // VALIDATE OFFICIAL WEBSITE URL
  const officialUrl = (() => {
    try {
      const value =
        selectedDetails?.official_app_url || "";

      const url = new URL(value);

      return ["http:", "https:"].includes(url.protocol)
        ? url.href
        : "";
    } catch {
      return "";
    }
  })();

  // ELIGIBILITY CHECK COUNTS
  const checks = selectedAnalysis?.checks || [];

  const passedCount = checks.filter(
    (item) =>
      String(item.result || "").toLowerCase() === "pass"
  ).length;

  const failedCount = checks.filter(
    (item) =>
      String(item.result || "").toLowerCase() === "fail"
  ).length;

  const reviewCount = checks.filter(
    (item) =>
      String(item.result || "").toLowerCase() === "review"
  ).length;

  return (
    <div className="eligibility-page">

      {/* SCHOLARSHIP LIST */}
      {!selectedScholarship && (
        <section className="eligibility-content">

          <div className="eligibility-page-heading">

            <span className="eligibility-eyebrow">
              ELIGIBILITY ANALYSIS
            </span>

            <h1>
              Eligible and recommended scholarships
            </h1>

            <p>
              Browse available scholarships and check how their
              eligibility criteria match your profile.
            </p>

            <div className="eligibility-search">
              <Search size={19} />

              <input
                type="text"
                placeholder="Search scholarships..."
                value={searchTerm}
                onChange={(event) =>
                  setSearchTerm(event.target.value)
                }
              />
            </div>

          </div>

          {/* LOADING */}
          {loading && (
            <div className="eligibility-empty">
              <RefreshCw size={24} />
              <p>
                Loading scholarships and calculating profile matches...
              </p>
            </div>
          )}

          {/* ERROR */}
          {!loading && error && (
            <div className="eligibility-empty">
              <AlertCircle size={28} />
              <p>{error}</p>

              <button
                onClick={() =>
                  setRefreshKey((key) => key + 1)
                }
              >
                Try Again
              </button>
            </div>
          )}

          {/* SCHOLARSHIP CARDS */}
          {!loading && !error && (
            <div className="eligibility-scholarship-list">

              {filteredScholarships.map((scholarship) => {

                const matchValue = scholarship.matchScore;

                const circumference = 2 * Math.PI * 42;

                const progress =
                  matchValue !== null
                    ? (circumference * matchValue) / 100
                    : 0;

                return (
                  <article
                    className="eligibility-scholarship-card"
                    key={scholarship.id}
                  >

                    <div
                      className="scholarship-initial"
                      style={{
                        backgroundColor: "#269b91",
                      }}
                    >
                      {scholarship.initial}
                    </div>

                    <div className="scholarship-information">

                      <span
                        className={`eligibility-status ${getEligibilityClass(
                          scholarship.eligibilityStatus
                        )}`}
                      >
                        {formatStatus(
                          scholarship.eligibilityStatus
                        )}
                      </span>

                      <h2>{scholarship.name}</h2>

                      <p className="scholarship-provider">
                        {scholarship.provider}
                      </p>

                      <p className="scholarship-meta">
                        {scholarship.amount}
                        {" · "}
                        Deadline {scholarship.deadline}
                      </p>

                      <p className="scholarship-verification">
                        Verification:{" "}
                        {formatStatus(
                          scholarship.verificationStatus
                        )}
                      </p>

                    </div>

                    {/* DYNAMIC CIRCULAR MATCH PERCENTAGE */}
                    <div
                      className="eligibility-match"
                      aria-label={
                        matchValue !== null
                          ? `${matchValue}% match`
                          : "Match score unavailable"
                      }
                    >

                      <div className="match-progress-circle">

                        <svg
                          viewBox="0 0 100 100"
                          role="img"
                          aria-hidden="true"
                        >

                          <circle
                            className="match-progress-track"
                            cx="50"
                            cy="50"
                            r="42"
                          />

                          <circle
                            className="match-progress-value"
                            cx="50"
                            cy="50"
                            r="42"
                            style={{
                              strokeDasharray:
                                `${progress} ${circumference}`,

                              strokeOpacity:
                                matchValue === null ||
                                matchValue === 0
                                  ? 0
                                  : 1,
                            }}
                          />

                        </svg>

                        <strong>
                          {matchValue !== null
                            ? `${matchValue}%`
                            : "N/A"}
                        </strong>

                      </div>

                      <span>Profile Match</span>

                    </div>

                    <button
                      className="view-analysis-button"
                      onClick={() =>
                        setSelectedScholarship(scholarship)
                      }
                    >
                      View Eligibility Analysis
                    </button>

                  </article>
                );
              })}

              {filteredScholarships.length === 0 && (
                <div className="eligibility-empty">
                  {searchTerm
                    ? "No matching scholarships found."
                    : "No publicly available scholarships were returned."}
                </div>
              )}

            </div>
          )}

        </section>
      )}

      {/* SELECTED SCHOLARSHIP ANALYSIS */}
      {selectedScholarship && (
        <section className="eligibility-detail-content">

          <button
            className="back-to-analysis"
            onClick={closeAnalysis}
          >
            <ArrowLeft size={16} />
            Back to eligibility analysis
          </button>

          {/* DETAIL LOADING */}
          {detailLoading && (
            <div className="eligibility-empty">
              <RefreshCw size={24} />
              <p>Loading eligibility analysis...</p>
            </div>
          )}

          {/* DETAIL ERROR */}
          {!detailLoading && detailError && (
            <div className="eligibility-empty">
              <AlertCircle size={28} />
              <p>{detailError}</p>

              <button
                onClick={() => {
                  const current = selectedScholarship;

                  setSelectedScholarship(null);

                  setTimeout(() => {
                    setSelectedScholarship(current);
                  }, 0);
                }}
              >
                Try Again
              </button>
            </div>
          )}

          {/* ELIGIBILITY DETAILS */}
          {!detailLoading &&
            !detailError &&
            selectedAnalysis && (
              <>

                <div className="detail-scholarship-header">

                  <div className="detail-scholarship-title">

                    <span
                      className={`eligibility-status ${getEligibilityClass(
                        selectedAnalysis.status
                      )}`}
                    >
                      {formatStatus(selectedAnalysis.status)}
                    </span>

                    <h1>{scholarshipName}</h1>

                    <p>{scholarshipProvider}</p>

                  </div>

                  <div className="detail-scholarship-facts">

                    <div>
                      <span>Scholarship amount</span>
                      <strong>{scholarshipAmount}</strong>
                    </div>

                    <div>
                      <span>Application deadline</span>
                      <strong>{scholarshipDeadline}</strong>
                    </div>

                  </div>

                </div>

                {/* MATCH SCORE */}
                <div className="detail-section-card">
                  <h2>Profile match</h2>

                  <p className="detail-section-subtitle">
                    Based on the eligibility checks returned by the server.
                  </p>

                  <strong className="detail-match-percentage">
                    {selectedAnalysis.matchScore !== null
                      ? `${selectedAnalysis.matchScore}%`
                      : "Not available"}
                  </strong>

                </div>

                {/* SUMMARY CARDS */}
                <div className="eligibility-summary-grid">

                  <div className="eligibility-summary-card">

                    <div className="summary-icon passed-icon">
                      <CheckCircle2 />
                    </div>

                    <div>
                      <span>Passed Criteria</span>
                      <strong>{passedCount}</strong>
                    </div>

                  </div>

                  <div className="eligibility-summary-card">

                    <div className="summary-icon failed-icon">
                      <XCircle />
                    </div>

                    <div>
                      <span>Failed Criteria</span>
                      <strong>{failedCount}</strong>
                    </div>

                  </div>

                  <div className="eligibility-summary-card">

                    <div className="summary-icon unknown-icon">
                      <Clock3 />
                    </div>

                    <div>
                      <span>Needs Review</span>
                      <strong>{reviewCount}</strong>
                    </div>

                  </div>

                </div>

                {/* ELIGIBILITY CHECKS */}
                <section className="detail-section-card">

                  <h2>
                    Detailed eligibility comparison
                  </h2>

                  <p className="detail-section-subtitle">
                    Eligibility checks returned by the server
                  </p>

                  {checks.length > 0 ? (

                    <div className="comparison-table-wrapper">

                      <table className="comparison-table">

                        <thead>
                          <tr>
                            <th>Eligibility Criteria</th>
                            <th>Result</th>
                            <th>Explanation</th>
                            <th>Requirement</th>
                          </tr>
                        </thead>

                        <tbody>

                          {checks.map((check, index) => (
                            <tr
                              key={`${check.rule || "rule"}-${index}`}
                            >

                              <td className="criterion-title">
                                {check.rule || "Eligibility rule"}
                              </td>

                              <td>
                                <span
                                  className={`comparison-status ${getCheckClass(
                                    check.result
                                  )}`}
                                >
                                  {formatStatus(check.result)}
                                </span>
                              </td>

                              <td className="comparison-explanation">
                                {check.reason ||
                                  "No explanation provided by the server."}
                              </td>

                              <td>
                                {check.mandatory === true
                                  ? "Mandatory"
                                  : check.mandatory === false
                                  ? "Optional"
                                  : "Not specified"}
                              </td>

                            </tr>
                          ))}

                        </tbody>

                      </table>

                    </div>

                  ) : (
                    <p>
                      No individual eligibility checks are
                      currently available.
                    </p>
                  )}

                </section>

                {/* REQUIRED DOCUMENTS */}
                <section className="detail-section-card documents-section">

                  <h2>Required documents</h2>

                  <p className="detail-section-subtitle">
                    Documents associated with this scholarship
                  </p>

                  {documents.length > 0 ? (

                    <div className="required-documents-list">

                      {documents.map((document, index) => (
                        <div
                          className="required-document-row"
                          key={
                            document.document_id ||
                            document.id ||
                            index
                          }
                        >

                          <div className="document-icon">
                            <FileText size={22} />
                          </div>

                          <div className="document-information">

                            <strong>
                              {document.document_name ||
                                document.name ||
                                document.title ||
                                "Document"}
                            </strong>

                            <p>
                              {document.description ||
                                document.details ||
                                "No additional information available."}
                            </p>

                          </div>

                          <span className="document-requirement">
                            {formatStatus(
                              document.requirement ||
                              document.document_type ||
                              "Not specified"
                            )}
                          </span>

                        </div>
                      ))}

                    </div>

                  ) : (
                    <p>
                      No document information is currently available.
                    </p>
                  )}

                </section>

                {/* OFFICIAL WEBSITE */}
                {officialUrl && (
                  <a
                    href={officialUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="scholarship-details-button"
                  >
                    Visit Official Scholarship Website
                    <ExternalLink size={18} />
                  </a>
                )}

                <p className="eligibility-final-note">
                  Important: This percentage is calculated from the
                  passed eligibility checks divided by the total
                  returned checks. It is an indicative profile-match
                  score, not an official scholarship approval or
                  probability of receiving the scholarship. Criteria
                  marked for review are not counted as passed.
                  Verify current eligibility, deadlines, and document
                  requirements with the official scholarship authority.
                </p>

              </>
            )}

        </section>
      )}

    </div>
  );
}

export default EligibilityAnalysis;
