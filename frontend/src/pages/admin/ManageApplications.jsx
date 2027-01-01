import { useCallback, useEffect, useMemo, useState } from "react";

import {
  Search,
  Eye,
  CheckCircle2,
  XCircle,
  Clock3,
  FileText,
  X,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  Save,
} from "lucide-react";

import api from "../../api/axios";
import "./ManageApplications.css";

const PAGE_SIZE = 10;

const EDITABLE_FIELDS = [
  "scholarship_name",
  "provider_name",
  "description",
  "applicable_category",
  "scholarship_status",
  "amount",
  "official_app_url",
  "deadline",
  "academic_requirement",
  "income_limit",
  "eligible_course",
];

function getRecords(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  if (Array.isArray(data?.imports)) return data.imports;
  return [];
}

function getStatus(status) {
  const value = String(status || "Pending").toLowerCase();

  if (value === "approved") return "Approved";
  if (value === "rejected") return "Rejected";

  return "Pending";
}

function getImportId(item) {
  return item.pending_id ?? item.id;
}

function formatDate(date) {
  if (!date) return "—";

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return date;
  }

  return parsedDate.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatAmount(amount) {
  if (amount === null || amount === undefined || amount === "") {
    return "Not specified";
  }

  const number = Number(amount);

  if (Number.isNaN(number)) {
    return amount;
  }

  return `₹${number.toLocaleString("en-IN")}`;
}

function getErrorMessage(error, fallback) {
  const data = error.response?.data;

  if (typeof data?.detail === "string") return data.detail;
  if (typeof data?.message === "string") return data.message;

  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(([field, messages]) => {
        const message = Array.isArray(messages)
          ? messages.join(", ")
          : String(messages);

        return `${field}: ${message}`;
      })
      .join(" | ");
  }

  return fallback;
}

function ManageApplications() {
  const [imports, setImports] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("Pending");

  const [selectedImport, setSelectedImport] = useState(null);
  const [formData, setFormData] = useState({});

  const [stats, setStats] = useState({
    total: 0,
    pending: 0,
    approved: 0,
    rejected: 0,
  });

  const [page, setPage] = useState(1);
  const [totalRecords, setTotalRecords] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [hasPrevious, setHasPrevious] = useState(false);

  const [loading, setLoading] = useState(true);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const [error, setError] = useState("");
  const [detailsError, setDetailsError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  // FETCH IMPORTED SCHOLARSHIPS
  const fetchImports = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const params = {
        page,
        page_size: PAGE_SIZE,
      };

      if (searchTerm.trim()) {
        params.search = searchTerm.trim();
      }

      if (statusFilter !== "All") {
        params.status = statusFilter;
      }

      const response = await api.get("admin/imports/", { params });
      const data = response.data;

      const records = getRecords(data).map((item) => ({
        ...item,
        id: getImportId(item),
        review_status: getStatus(item.review_status),
      }));

      setImports(records);
      setTotalRecords(data?.count ?? records.length);
      setHasNext(Boolean(data?.next));
      setHasPrevious(Boolean(data?.previous));
    } catch (err) {
      console.error("Failed to fetch imported scholarships:", err);

      setError(
        getErrorMessage(
          err,
          "Unable to load imported scholarships. Please try again."
        )
      );
    } finally {
      setLoading(false);
    }
  }, [page, searchTerm, statusFilter]);

  // FETCH STATISTICS
  const fetchStats = useCallback(async () => {
    try {
      const statuses = ["Pending", "Approved", "Rejected"];

      const responses = await Promise.all(
        statuses.map((status) =>
          api.get("admin/imports/", {
            params: {
              status,
              page: 1,
              page_size: 1,
            },
          })
        )
      );

      const counts = responses.map(
        (response) => response.data?.count ?? 0
      );

      setStats({
        total: counts.reduce((sum, count) => sum + count, 0),
        pending: counts[0],
        approved: counts[1],
        rejected: counts[2],
      });
    } catch (err) {
      console.error("Failed to fetch import statistics:", err);
    }
  }, []);

  useEffect(() => {
    fetchImports();
  }, [fetchImports]);

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  // OPEN IMPORT DETAILS
  const openImportDetails = async (item) => {
    setSelectedImport(item);
    setDetailsLoading(true);
    setDetailsError("");
    setSuccessMessage("");

    try {
      const response = await api.get(
        `admin/imports/${item.id}/`
      );

      const detail = response.data?.pending_import ?? response.data;

      setSelectedImport({
        ...item,
        ...detail,
        id: getImportId(detail) ?? item.id,
        review_status: getStatus(detail.review_status),
      });

      const editableData = {};

      EDITABLE_FIELDS.forEach((field) => {
        editableData[field] = detail[field] ?? "";
      });

      setFormData(editableData);
    } catch (err) {
      console.error("Failed to fetch import details:", err);

      setDetailsError(
        getErrorMessage(
          err,
          "Unable to load full import details."
        )
      );

      const editableData = {};

      EDITABLE_FIELDS.forEach((field) => {
        editableData[field] = item[field] ?? "";
      });

      setFormData(editableData);
    } finally {
      setDetailsLoading(false);
    }
  };

  // CLOSE DETAILS
  const closeDetails = () => {
    if (actionLoading) return;

    setSelectedImport(null);
    setDetailsError("");
    setSuccessMessage("");
    setFormData({});
  };

  // HANDLE FIELD CHANGE
  const handleFieldChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  // SAVE CORRECTIONS
  const saveCorrections = async () => {
    if (!selectedImport) return;

    try {
      setActionLoading(true);
      setDetailsError("");
      setSuccessMessage("");

      const payload = {};

      EDITABLE_FIELDS.forEach((field) => {
        payload[field] = formData[field];
      });

      if (payload.income_limit === "") {
        payload.income_limit = null;
      }

      if (payload.amount === "") {
        payload.amount = null;
      }

      await api.patch(
        `admin/imports/${selectedImport.id}/`,
        payload
      );

      setSuccessMessage("Scholarship corrections saved successfully.");

      await fetchImports();
      await fetchStats();

      const response = await api.get(
        `admin/imports/${selectedImport.id}/`
      );

      const detail = response.data?.pending_import ?? response.data;

      setSelectedImport({
        ...selectedImport,
        ...detail,
        id: getImportId(detail) ?? selectedImport.id,
        review_status: getStatus(detail.review_status),
      });

      const updatedForm = {};

      EDITABLE_FIELDS.forEach((field) => {
        updatedForm[field] = detail[field] ?? "";
      });

      setFormData(updatedForm);
    } catch (err) {
      console.error("Failed to save import corrections:", err);

      setDetailsError(
        getErrorMessage(
          err,
          "Unable to save corrections. Please try again."
        )
      );
    } finally {
      setActionLoading(false);
    }
  };

  // APPROVE OR REJECT IMPORT
  const reviewImport = async (action) => {
    if (!selectedImport) return;

    const actionLabel = action === "approve" ? "approve" : "reject";

    const confirmed = window.confirm(
      `Are you sure you want to ${actionLabel} this imported scholarship?`
    );

    if (!confirmed) return;

    try {
      setActionLoading(true);
      setDetailsError("");
      setSuccessMessage("");

      await api.post(
        `admin/imports/${selectedImport.id}/${action}/`
      );

      setSuccessMessage(
        `Imported scholarship ${actionLabel}d successfully.`
      );

      setSelectedImport(null);
      setFormData({});

      await fetchImports();
      await fetchStats();
    } catch (err) {
      console.error(`Failed to ${action} imported scholarship:`, err);

      setDetailsError(
        getErrorMessage(
          err,
          `Unable to ${actionLabel} this imported scholarship.`
        )
      );
    } finally {
      setActionLoading(false);
    }
  };

  // FILTER IMPORTS
  const filteredImports = useMemo(() => {
    return imports.filter(
      (item) => item.id !== undefined && item.id !== null
    );
  }, [imports]);

  // SEARCH
  const handleSearchChange = (event) => {
    setSearchTerm(event.target.value);
    setPage(1);
  };

  // STATUS FILTER
  const handleStatusChange = (event) => {
    setStatusFilter(event.target.value);
    setPage(1);
  };

  // PAGINATION
  const handlePreviousPage = () => {
    setPage((previous) => Math.max(1, previous - 1));
  };

  const handleNextPage = () => {
    setPage((previous) => previous + 1);
  };

  return (
    <div className="manage-applications-page">

      {/* PAGE HEADER */}

      <div className="applications-page-header">
        <div>
          <h1>Imported Scholarship Review</h1>
          <p>
            Review collected scholarship records before adding them
            to the main scholarship list.
          </p>
        </div>

        <button
          className="application-view-btn"
          onClick={() => {
            fetchImports();
            fetchStats();
          }}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {/* SUCCESS MESSAGE */}

      {successMessage && (
        <div className="students-success">
          {successMessage}
        </div>
      )}

      {/* STATISTICS */}

      <div className="application-stats">

        <div className="application-stat-card">
          <div className="application-stat-icon total">
            <FileText size={21} />
          </div>
          <div>
            <p>Total Imports</p>
            <h2>{stats.total}</h2>
          </div>
        </div>

        <div className="application-stat-card">
          <div className="application-stat-icon pending">
            <Clock3 size={21} />
          </div>
          <div>
            <p>Pending Review</p>
            <h2>{stats.pending}</h2>
          </div>
        </div>

        <div className="application-stat-card">
          <div className="application-stat-icon approved">
            <CheckCircle2 size={21} />
          </div>
          <div>
            <p>Approved</p>
            <h2>{stats.approved}</h2>
          </div>
        </div>

        <div className="application-stat-card">
          <div className="application-stat-icon rejected">
            <XCircle size={21} />
          </div>
          <div>
            <p>Rejected</p>
            <h2>{stats.rejected}</h2>
          </div>
        </div>

      </div>

      {/* APPLICATION TABLE SECTION */}

      <div className="applications-table-section">

        {/* TOOLBAR */}

        <div className="applications-toolbar">
          <div>
            <h2>Collected Scholarships</h2>
            <p>
              Review the source and details of imported scholarship records.
            </p>
          </div>

          <div className="applications-controls">

            <div className="application-search">
              <Search size={18} />

              <input
                type="text"
                placeholder="Search scholarship, provider or source..."
                value={searchTerm}
                onChange={handleSearchChange}
              />
            </div>

            <select
              value={statusFilter}
              onChange={handleStatusChange}
              aria-label="Filter by review status"
            >
              <option value="Pending">Pending</option>
              <option value="Approved">Approved</option>
              <option value="Rejected">Rejected</option>
              <option value="All">All Status</option>
            </select>

          </div>
        </div>

        {/* ERROR MESSAGE */}

        {error && (
          <div className="students-error">
            <p>{error}</p>

            <button onClick={fetchImports} disabled={loading}>
              <RefreshCw size={15} />
              Retry
            </button>
          </div>
        )}

        {/* TABLE */}

        <div className="applications-table-wrapper">

          <table className="applications-table">

            <thead>
              <tr>
                <th>Scholarship</th>
                <th>Provider</th>
                <th>Source</th>
                <th>Collected Date</th>
                <th>Amount</th>
                <th>Review Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="7" className="applications-empty">
                    Loading imported scholarships...
                  </td>
                </tr>
              ) : filteredImports.length > 0 ? (
                filteredImports.map((item) => (
                  <tr key={item.id}>

                    <td className="application-scholarship">
                      <strong>
                        {item.scholarship_name || "Not provided"}
                      </strong>
                    </td>

                    <td>
                      {item.provider_name || "Not provided"}
                    </td>

                    <td>
                      {item.source_name || "Not provided"}
                    </td>

                    <td>
                      {formatDate(item.collected_at)}
                    </td>

                    <td>
                      {formatAmount(item.amount)}
                    </td>

                    <td>
                      <span
                        className={`application-status ${item.review_status
                          .toLowerCase()
                          .replaceAll(" ", "-")}`}
                      >
                        {item.review_status}
                      </span>
                    </td>

                    <td>
                      <button
                        className="application-view-btn"
                        onClick={() => openImportDetails(item)}
                      >
                        <Eye size={17} />
                        Review
                      </button>
                    </td>

                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="applications-empty">
                    No imported scholarships found.
                  </td>
                </tr>
              )}
            </tbody>

          </table>

        </div>

        {/* IMPROVED PAGINATION */}

        <div className="applications-pagination">

          <div className="pagination-info">
            <span>
              Showing{" "}
              <strong>
                {totalRecords === 0
                  ? 0
                  : (page - 1) * PAGE_SIZE + 1}
              </strong>
              {" - "}
              <strong>
                {Math.min(page * PAGE_SIZE, totalRecords)}
              </strong>
              {" of "}
              <strong>{totalRecords}</strong> records
            </span>
          </div>

          <div className="pagination-controls">

            <button
              className="pagination-btn"
              onClick={handlePreviousPage}
              disabled={!hasPrevious || loading}
            >
              <ChevronLeft size={17} />
              <span>Previous</span>
            </button>

            <div className="pagination-current-page">
              {page}
            </div>

            <button
              className="pagination-btn"
              onClick={handleNextPage}
              disabled={!hasNext || loading}
            >
              <span>Next</span>
              <ChevronRight size={17} />
            </button>

          </div>

        </div>

      </div>

      {/* REVIEW MODAL */}

      {selectedImport && (
        <div
          className="application-modal-overlay"
          onClick={closeDetails}
        >
          <div
            className="application-modal"
            onClick={(event) => event.stopPropagation()}
          >

            {/* MODAL HEADER */}

            <div className="application-modal-header">
              <div>
                <h2>Imported Scholarship Details</h2>
                <p>Import ID: {selectedImport.id}</p>
              </div>

              <button
                className="application-modal-close"
                onClick={closeDetails}
                disabled={actionLoading}
              >
                <X size={21} />
              </button>
            </div>

            {/* MODAL BODY */}

            <div className="application-modal-body">

              {detailsLoading ? (
                <p>Loading import details...</p>
              ) : (
                <>

                  {/* DETAILS ERROR */}

                  {detailsError && (
                    <div className="students-error">
                      {detailsError}
                    </div>
                  )}

                  {/* ORIGINAL SOURCE INFORMATION */}

                  <div className="application-detail-group">
                    <h3>Original Source Information</h3>

                    <div className="application-detail-row">
                      <span>Source Name</span>
                      <strong>
                        {selectedImport.source_name || "Not provided"}
                      </strong>
                    </div>

                    <div className="application-detail-row">
                      <span>Source URL</span>

                      {selectedImport.source_url &&
                      /^https?:\/\//i.test(selectedImport.source_url) ? (
                        <a
                          href={selectedImport.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          Open source
                        </a>
                      ) : (
                        <strong>Not provided</strong>
                      )}
                    </div>

                    <div className="application-detail-row">
                      <span>Collected At</span>
                      <strong>
                        {formatDate(selectedImport.collected_at)}
                      </strong>
                    </div>

                    <div className="application-detail-row">
                      <span>Reviewed At</span>
                      <strong>
                        {formatDate(selectedImport.reviewed_at)}
                      </strong>
                    </div>
                  </div>

                  {/* RAW DATA */}

                  <div className="application-detail-group">
                    <h3>Imported Raw Data</h3>

                    <pre className="import-raw-data">
                      {selectedImport.raw_data
                        ? JSON.stringify(selectedImport.raw_data, null, 2)
                        : "No raw data available."}
                    </pre>
                  </div>

                  {/* SCHOLARSHIP INFORMATION */}

                  <div className="application-detail-group">
                    <h3>Scholarship Information</h3>

                    <p className="import-edit-note">
                      You can correct these fields before approving a pending import.
                    </p>

                    <label className="import-field">
                      Scholarship Name
                      <input
                        name="scholarship_name"
                        value={formData.scholarship_name ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Provider Name
                      <input
                        name="provider_name"
                        value={formData.provider_name ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Description
                      <textarea
                        name="description"
                        value={formData.description ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Applicable Category
                      <input
                        name="applicable_category"
                        value={formData.applicable_category ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Scholarship Status
                      <input
                        name="scholarship_status"
                        value={formData.scholarship_status ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Amount
                      <input
                        type="number"
                        min="0"
                        name="amount"
                        value={formData.amount ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Official Application URL
                      <input
                        type="url"
                        name="official_app_url"
                        value={formData.official_app_url ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Deadline
                      <input
                        type="date"
                        name="deadline"
                        value={String(formData.deadline ?? "").slice(0, 10)}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Academic Requirement
                      <textarea
                        name="academic_requirement"
                        value={formData.academic_requirement ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Income Limit
                      <input
                        type="number"
                        min="0"
                        name="income_limit"
                        value={formData.income_limit ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>

                    <label className="import-field">
                      Eligible Course
                      <input
                        name="eligible_course"
                        value={formData.eligible_course ?? ""}
                        onChange={handleFieldChange}
                        disabled={
                          actionLoading ||
                          selectedImport.review_status !== "Pending"
                        }
                      />
                    </label>
                  </div>

                  {/* REVIEW INFORMATION */}

                  <div className="application-detail-group">
                    <h3>Review Information</h3>

                    <div className="application-detail-row">
                      <span>Review Status</span>
                      <strong>
                        {selectedImport.review_status}
                      </strong>
                    </div>

                    <div className="application-detail-row">
                      <span>Reviewed By</span>
                      <strong>
                        {selectedImport.reviewed_by || "Not reviewed"}
                      </strong>
                    </div>

                    {selectedImport.approved_scholarship && (
                      <div className="application-detail-row">
                        <span>Approved Scholarship</span>
                        <strong>
                          {selectedImport.approved_scholarship}
                        </strong>
                      </div>
                    )}
                  </div>

                </>
              )}

            </div>

            {/* MODAL ACTIONS */}

            <div className="application-modal-actions">

              {selectedImport.review_status === "Pending" && (
                <>

                  <button
                    className="application-review-btn"
                    onClick={saveCorrections}
                    disabled={actionLoading || detailsLoading}
                  >
                    <Save size={16} />
                    Save Corrections
                  </button>

                  <button
                    className="application-reject-btn"
                    onClick={() => reviewImport("reject")}
                    disabled={actionLoading || detailsLoading}
                  >
                    <XCircle size={16} />
                    Reject
                  </button>

                  <button
                    className="application-approve-btn"
                    onClick={() => reviewImport("approve")}
                    disabled={actionLoading || detailsLoading}
                  >
                    <CheckCircle2 size={16} />
                    Approve
                  </button>

                </>
              )}

              {actionLoading && <span>Processing...</span>}

            </div>

          </div>
        </div>
      )}

    </div>
  );
}

export default ManageApplications;