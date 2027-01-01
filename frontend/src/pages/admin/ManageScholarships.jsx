
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Search,
  Plus,
  GraduationCap,
  CheckCircle,
  Clock,
  XCircle,
  Eye,
  Pencil,
  Trash2,
  X,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import api from "../../api/axios";
import "./ManageScholarships.css";

function formatCurrency(value) {
  if (value === null || value === undefined || value === "") {
    return "Not specified";
  }

  const amount = Number(
    String(value).replace(/[₹,\s]/g, "")
  );

  if (!Number.isFinite(amount)) return String(value);

  return `₹${amount.toLocaleString("en-IN")}`;
}

function formatDeadline(value) {
  if (!value) return "Not specified";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return String(value);

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function getStatus(item) {
  const status = String(
    item.scholarship_status || item.status || ""
  ).trim().toLowerCase();

  if (status.includes("active")) return "Active";
  if (status.includes("pending")) return "Pending";
  if (status.includes("expired") || status.includes("closed")) {
    return "Expired";
  }

  if (status) {
    return status.charAt(0).toUpperCase() + status.slice(1);
  }

  if (item.deadline) {
    const deadline = new Date(item.deadline);

    if (
      !Number.isNaN(deadline.getTime()) &&
      deadline < new Date()
    ) {
      return "Expired";
    }
  }

  return "Pending";
}

function normalizeScholarship(item) {
  const id =
    item.scholarship_id ??
    item.id ??
    item.scholarship?.scholarship_id ??
    item.scholarship?.id;

  return {
    ...item,
    id,
    name:
      item.scholarship_name ||
      item.name ||
      item.scholarship?.scholarship_name ||
      "Untitled Scholarship",
    provider:
      item.provider_name ||
      item.provider ||
      "Not specified",
    category:
      item.applicable_category ||
      item.category ||
      "Not specified",
    level:
      item.eligible_course ||
      item.level ||
      "Not specified",
    amount: item.amount ?? "",
    deadline: item.deadline || "",
    status: getStatus(item),
    type:
      item.type ||
      item.scholarship_type ||
      "Not specified",
    description:
      item.description ||
      "No description available.",
  };
}

function getScholarshipRecords(responseData) {
  if (Array.isArray(responseData)) {
    return responseData;
  }

  if (Array.isArray(responseData?.results)) {
    return responseData.results;
  }

  if (Array.isArray(responseData?.scholarships)) {
    return responseData.scholarships;
  }

  if (Array.isArray(responseData?.data)) {
    return responseData.data;
  }

  return [];
}

function ManageScholarships() {
  const navigate = useNavigate();

  const [scholarships, setScholarships] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deletingId, setDeletingId] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [typeFilter, setTypeFilter] = useState("All");
  const [selectedScholarship, setSelectedScholarship] = useState(null);

  const [refreshKey, setRefreshKey] = useState(0);

  // Fetch scholarship records from backend
  useEffect(() => {
    let active = true;

    const fetchScholarships = async () => {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("scholarships/");

        const records = getScholarshipRecords(response.data);

        const normalizedRecords = records
          .map(normalizeScholarship)
          .filter((item) => item.id !== undefined && item.id !== null);

        if (active) {
          setScholarships(normalizedRecords);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              err.response?.data?.message ||
              "Unable to load scholarships. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    fetchScholarships();

    return () => {
      active = false;
    };
  }, [refreshKey]);

  // Statistics
  const totalScholarships = scholarships.length;

  const activeCount = scholarships.filter(
    (item) => item.status === "Active"
  ).length;

  const pendingCount = scholarships.filter(
    (item) => item.status === "Pending"
  ).length;

  const expiredCount = scholarships.filter(
    (item) => item.status === "Expired"
  ).length;

  // Search and filters
  const filteredScholarships = useMemo(() => {
    const search = searchTerm.trim().toLowerCase();

    return scholarships.filter((item) => {
      const matchesSearch =
        item.name.toLowerCase().includes(search) ||
        item.provider.toLowerCase().includes(search);

      const matchesStatus =
        statusFilter === "All" ||
        item.status === statusFilter;

      const matchesType =
        typeFilter === "All" ||
        item.type.toLowerCase() === typeFilter.toLowerCase();

      return matchesSearch && matchesStatus && matchesType;
    });
  }, [scholarships, searchTerm, statusFilter, typeFilter]);

  // Delete scholarship through backend
  const handleDelete = async (id) => {
    if (id === undefined || id === null || id === "") {
      window.alert("Scholarship ID is missing.");
      return;
    }

    const confirmed = window.confirm(
      "Are you sure you want to delete this scholarship?"
    );

    if (!confirmed) return;

    try {
      setDeletingId(id);

      await api.delete(`scholarships/${id}/delete/`);

      setScholarships((previous) =>
        previous.filter(
          (item) => String(item.id) !== String(id)
        )
      );

      setSelectedScholarship((previous) =>
        previous && String(previous.id) === String(id)
          ? null
          : previous
      );
    } catch (err) {
      window.alert(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to delete scholarship. Please try again."
      );
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="manage-scholarships">

      {/* Page Heading */}
      <div className="scholarships-page-heading">
        <div>
          <h1>Manage Scholarships</h1>
          <p>
            Add, view and manage scholarship records on ScholarSpot.
          </p>
        </div>

        <button
          type="button"
          className="add-scholarship-btn"
          onClick={() => navigate("/admin/scholarships/add")}
        >
          <Plus size={19} />
          Add Scholarship
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="admin-dashboard-card">
          <AlertCircle size={20} />
          <p>{error}</p>

          <button
            type="button"
            onClick={() => setRefreshKey((prev) => prev + 1)}
          >
            <RefreshCw size={16} />
            Retry
          </button>
        </div>
      )}

      {/* Statistics */}
      <div className="scholarship-stats-grid">

        <div className="scholarship-stat-card">
          <div className="scholarship-stat-icon blue">
            <GraduationCap size={23} />
          </div>
          <div>
            <p>Total Scholarships</p>
            <h2>{loading ? "..." : totalScholarships}</h2>
          </div>
        </div>

        <div className="scholarship-stat-card">
          <div className="scholarship-stat-icon green">
            <CheckCircle size={23} />
          </div>
          <div>
            <p>Active</p>
            <h2>{loading ? "..." : activeCount}</h2>
          </div>
        </div>

        <div className="scholarship-stat-card">
          <div className="scholarship-stat-icon orange">
            <Clock size={23} />
          </div>
          <div>
            <p>Pending</p>
            <h2>{loading ? "..." : pendingCount}</h2>
          </div>
        </div>

        <div className="scholarship-stat-card">
          <div className="scholarship-stat-icon red">
            <XCircle size={23} />
          </div>
          <div>
            <p>Expired</p>
            <h2>{loading ? "..." : expiredCount}</h2>
          </div>
        </div>

      </div>

      {/* Scholarship Table */}
      <section className="scholarship-management-card">

        <div className="scholarship-table-heading">
          <div>
            <h2>All Scholarships</h2>
            <p>Manage your scholarship records here.</p>
          </div>

          <span className="scholarship-record-count">
            {loading
              ? "Loading..."
              : `${filteredScholarships.length} records`}
          </span>
        </div>

        {/* Search and Filters */}
        <div className="scholarship-filters">

          <div className="scholarship-search">
            <Search size={19} />

            <input
              type="text"
              placeholder="Search by scholarship or provider..."
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
          >
            <option value="All">All Status</option>
            <option value="Active">Active</option>
            <option value="Pending">Pending</option>
            <option value="Expired">Expired</option>
          </select>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
          >
            <option value="All">All Providers</option>
            <option value="Government">Government</option>
            <option value="Private">Private</option>
          </select>

        </div>

        {/* Table */}
        <div className="scholarship-table-wrapper">
          <table className="scholarship-management-table">

            <thead>
              <tr>
                <th>Scholarship</th>
                <th>Provider</th>
                <th>Category</th>
                <th>Education</th>
                <th>Amount</th>
                <th>Deadline</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" className="no-scholarships">
                    Loading scholarships...
                  </td>
                </tr>
              ) : filteredScholarships.length > 0 ? (
                filteredScholarships.map((item) => (
                  <tr key={item.id}>

                    <td className="scholarship-name-cell">
                      {item.name}
                    </td>

                    <td>{item.provider}</td>
                    <td>{item.category}</td>
                    <td>{item.level}</td>
                    <td>{formatCurrency(item.amount)}</td>
                    <td>{formatDeadline(item.deadline)}</td>

                    <td>
                      <span
                        className={`scholarship-status ${item.status.toLowerCase()}`}
                      >
                        {item.status}
                      </span>
                    </td>

                    <td>
                      <div className="scholarship-action-buttons">

                        <button
                          type="button"
                          title="View"
                          onClick={() => setSelectedScholarship(item)}
                        >
                          <Eye size={17} />
                        </button>

                        <button
                          type="button"
                          title="Edit"
                          onClick={() =>
                            navigate("/admin/scholarships/add", {
                              state: { scholarship: item },
                            })
                          }
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          type="button"
                          title="Delete"
                          className="delete-scholarship-btn"
                          disabled={
                            String(deletingId) === String(item.id)
                          }
                          onClick={() => handleDelete(item.id)}
                        >
                          <Trash2 size={17} />
                        </button>

                      </div>
                    </td>

                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8" className="no-scholarships">
                    No scholarships found.
                  </td>
                </tr>
              )}
            </tbody>

          </table>
        </div>
      </section>

      {/* View Details Modal */}
      {selectedScholarship && (
        <div
          className="scholarship-modal-overlay"
          onClick={() => setSelectedScholarship(null)}
        >
          <div
            className="scholarship-view-modal"
            onClick={(event) => event.stopPropagation()}
          >

            <div className="scholarship-modal-heading">
              <h2>Scholarship Details</h2>

              <button
                type="button"
                onClick={() => setSelectedScholarship(null)}
              >
                <X size={21} />
              </button>
            </div>

            <h3>{selectedScholarship.name}</h3>

            <p>{selectedScholarship.description}</p>

            <div className="scholarship-modal-details">
              <p>
                <strong>Provider:</strong>{" "}
                {selectedScholarship.provider}
              </p>

              <p>
                <strong>Type:</strong>{" "}
                {selectedScholarship.type}
              </p>

              <p>
                <strong>Category:</strong>{" "}
                {selectedScholarship.category}
              </p>

              <p>
                <strong>Education:</strong>{" "}
                {selectedScholarship.level}
              </p>

              <p>
                <strong>Amount:</strong>{" "}
                {formatCurrency(selectedScholarship.amount)}
              </p>

              <p>
                <strong>Deadline:</strong>{" "}
                {formatDeadline(selectedScholarship.deadline)}
              </p>

              <p>
                <strong>Status:</strong>{" "}
                {selectedScholarship.status}
              </p>
            </div>

            <button
              type="button"
              className="scholarship-modal-close-btn"
              onClick={() => setSelectedScholarship(null)}
            >
              Close
            </button>

          </div>
        </div>
      )}

    </div>
  );
}

export default ManageScholarships;
