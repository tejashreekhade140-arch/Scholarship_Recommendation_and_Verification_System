
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import {
  ArrowLeft,
  ExternalLink,
  FileText,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  ShieldCheck,
} from "lucide-react";

import api from "../api/axios";
import "./ScholarshipDetails.css";

function formatDate(value) {
  if (!value) return "Not specified";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "Not specified";
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value).replaceAll("_", " ");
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

function getArray(data, keys = []) {
  if (Array.isArray(data)) return data;

  if (data && typeof data === "object") {
    for (const key of keys) {
      if (Array.isArray(data[key])) {
        return data[key];
      }
    }
  }

  return [];
}

function getOfficialUrl(value) {
  try {
    const url = new URL(value || "");

    return ["http:", "https:"].includes(url.protocol)
      ? url.href
      : "";
  } catch {
    return "";
  }
}

function ScholarshipDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [scholarship, setScholarship] = useState(null);
  const [criteria, setCriteria] = useState([]);
  const [documents, setDocuments] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [criteriaError, setCriteriaError] = useState("");
  const [documentsError, setDocumentsError] = useState("");

  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;

    const fetchScholarshipDetails = async () => {
      setLoading(true);
      setError("");
      setCriteriaError("");
      setDocumentsError("");

      setScholarship(null);
      setCriteria([]);
      setDocuments([]);

      try {
        // Fetch main scholarship information.
        const detailsResult = await api.get(
          `scholarships/${id}/`
        );

        if (!active) return;

        const responseData = detailsResult.data;

        const scholarshipData =
          responseData?.scholarship || responseData;

        if (
          !scholarshipData ||
          typeof scholarshipData !== "object" ||
          Array.isArray(scholarshipData)
        ) {
          throw new Error(
            "Invalid scholarship information received."
          );
        }

        setScholarship({
          id:
            scholarshipData.scholarship_id ||
            scholarshipData.id ||
            id,

          name:
            scholarshipData.scholarship_name ||
            scholarshipData.name ||
            "Scholarship details",

          provider:
            scholarshipData.provider_name ||
            scholarshipData.provider ||
            "Provider not specified",

          amount: scholarshipData.amount,

          scholarshipStatus:
            scholarshipData.scholarship_status ||
            "Status not specified",

          verificationStatus:
            scholarshipData.verification_status ||
            "Status unavailable",

          description:
            scholarshipData.description ||
            "No description available.",

          category:
            scholarshipData.applicable_category ||
            "Not specified",

          course:
            scholarshipData.eligible_course ||
            "Not specified",

          academicRequirement:
            scholarshipData.academic_requirement ||
            "Not specified",

          incomeLimit:
            scholarshipData.income_limit,

          deadline:
            scholarshipData.deadline || null,

          officialWebsite:
            scholarshipData.official_app_url || "",
        });

        // Fetch criteria and documents independently.
        const [criteriaResult, documentsResult] =
          await Promise.allSettled([
            api.get(`scholarships/${id}/criteria/`),
            api.get(`scholarships/${id}/documents/`),
          ]);

        if (!active) return;

        // Eligibility criteria.
        if (criteriaResult.status === "fulfilled") {
          const criteriaData = getArray(
            criteriaResult.value.data,
            ["criteria", "results"]
          );

          setCriteria(criteriaData);
        } else {
          setCriteriaError(
            criteriaResult.reason?.response?.data?.detail ||
              "Eligibility criteria are currently unavailable."
          );
        }

        // Required documents.
        if (documentsResult.status === "fulfilled") {
          const documentsData = getArray(
            documentsResult.value.data,
            ["documents", "results"]
          );

          setDocuments(documentsData);
        } else {
          setDocumentsError(
            documentsResult.reason?.response?.data?.detail ||
              "Required document information is currently unavailable."
          );
        }
      } catch (err) {
        if (!active) return;

        setError(
          err.response?.data?.detail ||
            err.response?.data?.message ||
            err.message ||
            "Unable to load scholarship details."
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    if (id) {
      fetchScholarshipDetails();
    } else {
      setError("Scholarship ID is missing.");
      setLoading(false);
    }

    return () => {
      active = false;
    };
  }, [id, refreshKey]);

  const officialUrl = getOfficialUrl(
    scholarship?.officialWebsite
  );

  // Loading screen.
  if (loading) {
    return (
      <div className="scholarship-details-page">
        <div className="scholarship-loading">
          <RefreshCw
            className="scholarship-spinner"
            size={28}
          />

          <p>Loading scholarship details...</p>
        </div>
      </div>
    );
  }

  // Error screen.
  if (error || !scholarship) {
    return (
      <div className="scholarship-not-found">
        <AlertCircle size={35} />

        <h2>Unable to load scholarship</h2>

        <p>
          {error || "Scholarship information is unavailable."}
        </p>

        <button
          onClick={() =>
            setRefreshKey((previous) => previous + 1)
          }
        >
          <RefreshCw size={16} />
          Try again
        </button>

        <button onClick={() => navigate("/explore")}>
          Back to scholarships
        </button>
      </div>
    );
  }

  return (
    <div className="scholarship-details-page">

      {/* BACK BUTTON */}

      <button
        className="scholarship-back-button"
        onClick={() => navigate(-1)}
      >
        <ArrowLeft size={16} />
        Back to scholarships
      </button>

      {/* SCHOLARSHIP HEADER */}

      <section className="scholarship-hero-card">
        <div className="scholarship-identity">

          <div className="scholarship-logo">
            {scholarship.name.charAt(0).toUpperCase()}
          </div>

          <div>
            <span className="scholarship-active">
              {scholarship.scholarshipStatus}
            </span>

            <h1>{scholarship.name}</h1>

            <p>{scholarship.provider}</p>
          </div>
        </div>

        <div className="scholarship-value">
          <span>Scholarship value</span>

          <h2>
            {formatAmount(scholarship.amount)}
          </h2>
        </div>
      </section>

      {/* SCHOLARSHIP INFORMATION */}

      <section className="scholarship-information-card">
        <h2>Scholarship information</h2>

        <p className="scholarship-description">
          {scholarship.description}
        </p>

        <div className="scholarship-info-grid">

          <div>
            <span>Verification status</span>

            <strong>
              <ShieldCheck size={15} />
              {" "}{formatValue(scholarship.verificationStatus)}
            </strong>
          </div>

          <div>
            <span>Applicable category</span>

            <strong>
              {formatValue(scholarship.category)}
            </strong>
          </div>

          <div>
            <span>Eligible course</span>

            <strong>
              {formatValue(scholarship.course)}
            </strong>
          </div>

          <div>
            <span>Academic requirement</span>

            <strong>
              {formatValue(scholarship.academicRequirement)}
            </strong>
          </div>

          <div>
            <span>Annual income limit</span>

            <strong>
              {formatAmount(scholarship.incomeLimit)}
            </strong>
          </div>

          <div>
            <span>Application deadline</span>

            <strong>
              {formatDate(scholarship.deadline)}
            </strong>
          </div>

          <div>
            <span>Official application URL</span>

            <strong className="scholarship-url">
              {officialUrl || "Not available"}
            </strong>
          </div>

        </div>

        {officialUrl && (
          <a
            href={officialUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="scholarship-official-button"
          >
            Visit Official Scholarship Website

            <ExternalLink size={19} />
          </a>
        )}
      </section>

      {/* ELIGIBILITY CRITERIA */}

      <section className="scholarship-documents-card">
        <h2>Eligibility criteria</h2>

        <p>
          Criteria associated with this scholarship
        </p>

        {criteriaError ? (
          <p>{criteriaError}</p>
        ) : criteria.length > 0 ? (
          <div className="scholarship-document-list">

            {criteria.map((item, index) => (
              <div
                className="scholarship-document-item"
                key={
                  item.criteria_id ||
                  item.id ||
                  index
                }
              >
                <div className="document-icon">
                  <CheckCircle2 size={22} />
                </div>

                <div className="document-information">
                  <strong>
                    {formatValue(item.criteria_name)}
                  </strong>

                  <span>
                    Type: {formatValue(item.criteria_type)}
                  </span>

                  {item.state && (
                    <span>
                      State: {formatValue(item.state)}
                    </span>
                  )}

                  {item.comparison_operator && (
                    <span>
                      Condition:{" "}
                      {formatValue(item.comparison_operator)}
                    </span>
                  )}

                  {item.criteria_value !== undefined && (
                    <span>
                      Required value:{" "}
                      {formatValue(item.criteria_value)}
                    </span>
                  )}
                </div>

                <span className="document-type">
                  {item.is_mandatory
                    ? "Mandatory"
                    : "Optional"}
                </span>
              </div>
            ))}

          </div>
        ) : (
          <p className="scholarship-no-documents">
            No eligibility criteria are currently available.
          </p>
        )}
      </section>

      {/* REQUIRED DOCUMENTS */}

      <section className="scholarship-documents-card">
        <h2>Required documents</h2>

        <p>
          Documents associated with this scholarship
        </p>

        {documentsError ? (
          <p>{documentsError}</p>
        ) : documents.length > 0 ? (
          <div className="scholarship-document-list">

            {documents.map((document, index) => {
              const documentName =
                document.document_name ||
                document.name ||
                document.title ||
                "Document";

              const documentDescription =
                document.description ||
                "No additional information available.";

              return (
                <div
                  className="scholarship-document-item"
                  key={
                    document.required_doc_id ||
                    document.document_id ||
                    document.id ||
                    index
                  }
                >
                  <div className="document-icon">
                    <FileText size={22} />
                  </div>

                  <div className="document-information">
                    <strong>{documentName}</strong>

                    <span>{documentDescription}</span>
                  </div>

                  <span className="document-type">
                    {document.is_mandatory
                      ? "Mandatory"
                      : "Optional"}
                  </span>
                </div>
              );
            })}

          </div>
        ) : (
          <p className="scholarship-no-documents">
            No document information is currently available.
          </p>
        )}
      </section>

      {/* DISCLAIMER */}

      <div className="scholarship-disclaimer">
        <strong>Preliminary information only.</strong>

        {" "}Please verify current eligibility, deadlines and
        document requirements with the official scholarship authority.
      </div>

    </div>
  );
}

export default ScholarshipDetails;
