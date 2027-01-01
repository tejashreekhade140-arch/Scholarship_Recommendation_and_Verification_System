import { useCallback, useEffect, useMemo, useState } from "react";

import {
  Search,
  Users,
  UserCheck,
  UserX,
  Eye,
  X,
} from "lucide-react";

import api from "../../api/axios";
import "./ManageStudents.css";

const PAGE_SIZE = 10;

function getStudentStatus(student) {
  if (
    student.is_active === false ||
    String(student.status || "").toLowerCase() === "inactive"
  ) {
    return "Inactive";
  }

  if (
    student.is_active === true ||
    String(student.status || "").toLowerCase() === "active"
  ) {
    return "Active";
  }

  return "Unknown";
}

function normalizeStudent(student) {
  const user = student.user || {};
  const profile = student.profile || student.student_profile || {};

  return {
    ...student,

    id:
      student.user_id ??
      student.id ??
      student.student_id ??
      user.id,

    name:
      student.name ??
      student.full_name ??
      user.name ??
      user.full_name ??
      student.username ??
      user.username ??
      "Not provided",

    email:
      student.email ??
      user.email ??
      "Not provided",

    phone:
      student.phone ??
      student.phone_number ??
      profile.phone ??
      profile.phone_number ??
      user.phone ??
      "Not provided",

    education:
      student.education ??
      student.course ??
      student.education_level ??
      student.course_name ??
      profile.course ??
      profile.course_name ??
      "Not provided",

    institution:
      student.institution ??
      student.institution_name ??
      profile.institution ??
      profile.institution_name ??
      "Not provided",

    state:
      student.state ??
      student.domicile_state ??
      profile.domicile_state ??
      "Not provided",

    status: getStudentStatus(student),
  };
}

function getStudentList(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  if (Array.isArray(data?.students)) return data.students;
  if (Array.isArray(data?.data)) return data.data;

  return [];
}

function ManageStudents() {
  const [students, setStudents] = useState([]);

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  const [selectedStudent, setSelectedStudent] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState("");

  const [updatingId, setUpdatingId] = useState(null);

  const [page, setPage] = useState(1);
  const [totalRecords, setTotalRecords] = useState(0);

  // Fetch students from backend
  const fetchStudents = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("admin/students/", {
        params: {
          search: searchTerm.trim(),
          status: statusFilter.toLowerCase(),
          page,
          page_size: PAGE_SIZE,
        },
      });

      const data = response.data || {};
      const studentList = getStudentList(data);

      const normalizedStudents = studentList
        .map(normalizeStudent)
        .filter(
          (student) =>
            student.id !== undefined && student.id !== null
        );

      setStudents(normalizedStudents);
      setTotalRecords(data.count ?? normalizedStudents.length);
    } catch (err) {
      console.error("Failed to fetch students:", err);

      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load students. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [searchTerm, statusFilter, page]);

  useEffect(() => {
    fetchStudents();
  }, [fetchStudents]);

  // Counts for the currently loaded page
  const activeCount = students.filter(
    (student) => student.status === "Active"
  ).length;

  const inactiveCount = students.filter(
    (student) => student.status === "Inactive"
  ).length;

  const totalPages = Math.max(
    1,
    Math.ceil(totalRecords / PAGE_SIZE)
  );

  // Keep search results derived from backend response
  const filteredStudents = useMemo(
    () => students,
    [students]
  );

  const handleSearch = (value) => {
    setSearchTerm(value);
    setPage(1);
  };

  const handleStatusFilter = (value) => {
    setStatusFilter(value);
    setPage(1);
  };

  // Fetch individual student details
  const viewStudentDetails = async (student) => {
    setSelectedStudent(student);
    setDetailsLoading(true);
    setDetailsError("");

    try {
      const response = await api.get(
        `admin/students/${student.id}/`
      );

      const detailData =
        response.data?.student ?? response.data;

      const detailedStudent = normalizeStudent(detailData);

      setSelectedStudent((current) => {
        if (
          !current ||
          String(current.id) !== String(student.id)
        ) {
          return current;
        }

        return {
          ...current,
          ...detailedStudent,
        };
      });
    } catch (err) {
      console.error("Failed to fetch student details:", err);

      setDetailsError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load additional student details. Showing available information."
      );
    } finally {
      setDetailsLoading(false);
    }
  };

  // Activate or deactivate a student account
  const toggleStudentStatus = async (student) => {
    const currentlyActive = student.status === "Active";
    const newStatus = !currentlyActive;

    const action = newStatus ? "activate" : "deactivate";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} ${student.name}'s account?`
    );

    if (!confirmed) return;

    try {
      setUpdatingId(student.id);
      setError("");

      await api.patch(
        `admin/students/${student.id}/status/`,
        {
          is_active: newStatus,
        }
      );

      // Update the visible student record
      setStudents((previous) =>
        previous.map((item) =>
          String(item.id) === String(student.id)
            ? {
                ...item,
                is_active: newStatus,
                status: newStatus ? "Active" : "Inactive",
              }
            : item
        )
      );

      // Update the open details modal if applicable
      setSelectedStudent((current) => {
        if (
          !current ||
          String(current.id) !== String(student.id)
        ) {
          return current;
        }

        return {
          ...current,
          is_active: newStatus,
          status: newStatus ? "Active" : "Inactive",
        };
      });
    } catch (err) {
      console.error("Student status update failed:", err);

      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          `Unable to ${action} this student account.`
      );
    } finally {
      setUpdatingId(null);
    }
  };

  const closeStudentDetails = () => {
    setSelectedStudent(null);
    setDetailsError("");
  };

  return (
    <div className="manage-students-page">

      {/* Page Header */}
      <div className="students-page-heading">
        <div>
          <h1>Manage Students</h1>
          <p>
            View and manage students registered on ScholarSpot.
          </p>
        </div>
      </div>

      {/* Statistics */}
      <div className="students-stats-grid">

        <div className="students-stat-card">
          <div className="students-stat-icon blue">
            <Users size={23} />
          </div>

          <div>
            <p>Total Students</p>
            <h2>{totalRecords}</h2>
          </div>
        </div>

        <div className="students-stat-card">
          <div className="students-stat-icon green">
            <UserCheck size={23} />
          </div>

          <div>
            <p>Active on Page</p>
            <h2>{activeCount}</h2>
          </div>
        </div>

        <div className="students-stat-card">
          <div className="students-stat-icon red">
            <UserX size={23} />
          </div>

          <div>
            <p>Inactive on Page</p>
            <h2>{inactiveCount}</h2>
          </div>
        </div>

      </div>

      {/* Student Management Table */}
      <section className="students-management-card">

        <div className="students-table-heading">
          <div>
            <h2>Registered Students</h2>
            <p>
              Student accounts and their current status.
            </p>
          </div>

          <span className="students-record-count">
            {totalRecords} records
          </span>
        </div>

        {/* Search and Filter */}
        <div className="students-filters">

          <div className="students-search">
            <Search size={19} />

            <input
              type="text"
              placeholder="Search by name, email or institution..."
              value={searchTerm}
              onChange={(event) =>
                handleSearch(event.target.value)
              }
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) =>
              handleStatusFilter(event.target.value)
            }
          >
            <option value="All">All Students</option>
            <option value="Active">Active</option>
            <option value="Inactive">Inactive</option>
          </select>

        </div>

        {/* Error Message */}
        {error && (
          <div className="students-error">
            <p>{error}</p>

            <button
              onClick={fetchStudents}
              disabled={loading}
            >
              Retry
            </button>
          </div>
        )}

        {/* Student Table */}
        <div className="students-table-wrapper">

          <table className="students-management-table">

            <thead>
              <tr>
                <th>Student</th>
                <th>Email</th>
                <th>Education</th>
                <th>Institution</th>
                <th>State</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>

              {loading ? (
                <tr>
                  <td colSpan="7" className="no-students">
                    Loading students...
                  </td>
                </tr>
              ) : error ? (
                <tr>
                  <td colSpan="7" className="no-students">
                    Student records could not be loaded.
                  </td>
                </tr>
              ) : filteredStudents.length > 0 ? (
                filteredStudents.map((student) => (
                  <tr key={student.id}>

                    <td className="student-name-cell">
                      {student.name}
                    </td>

                    <td>{student.email}</td>
                    <td>{student.education}</td>
                    <td>{student.institution}</td>
                    <td>{student.state}</td>

                    <td>
                      <span
                        className={`student-status ${student.status.toLowerCase()}`}
                      >
                        {student.status}
                      </span>
                    </td>

                    <td>
                      <div className="student-action-buttons">

                        <button
                          title="View details"
                          onClick={() =>
                            viewStudentDetails(student)
                          }
                        >
                          <Eye size={17} />
                        </button>

                        <button
                          title={
                            student.status === "Active"
                              ? "Deactivate student"
                              : "Activate student"
                          }
                          onClick={() =>
                            toggleStudentStatus(student)
                          }
                          disabled={
                            updatingId !== null ||
                            student.status === "Unknown"
                          }
                        >
                          {student.status === "Active" ? (
                            <UserX size={17} />
                          ) : (
                            <UserCheck size={17} />
                          )}
                        </button>

                      </div>
                    </td>

                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="no-students">
                    No students found.
                  </td>
                </tr>
              )}

            </tbody>

          </table>

        </div>

        {/* Pagination */}
        {!loading && !error && totalPages > 1 && (
          <div className="students-pagination">

            <button
              onClick={() =>
                setPage((previous) =>
                  Math.max(1, previous - 1)
                )
              }
              disabled={page === 1}
            >
              Previous
            </button>

            <span>
              Page {page} of {totalPages}
            </span>

            <button
              onClick={() =>
                setPage((previous) =>
                  Math.min(totalPages, previous + 1)
                )
              }
              disabled={page === totalPages}
            >
              Next
            </button>

          </div>
        )}

      </section>

      {/* Student Details Modal */}
      {selectedStudent && (
        <div
          className="student-modal-overlay"
          onClick={closeStudentDetails}
        >
          <div
            className="student-details-modal"
            onClick={(event) => event.stopPropagation()}
          >

            <div className="student-modal-heading">
              <h2>Student Details</h2>

              <button onClick={closeStudentDetails}>
                <X size={21} />
              </button>
            </div>

            {detailsLoading ? (
              <p>Loading student details...</p>
            ) : (
              <>
                <div className="student-profile-initial">
                  {String(selectedStudent.name || "?")
                    .charAt(0)
                    .toUpperCase()}
                </div>

                <h3>{selectedStudent.name}</h3>

                <p className="student-modal-email">
                  {selectedStudent.email}
                </p>

                {detailsError && (
                  <p className="students-error">
                    {detailsError}
                  </p>
                )}

                <div className="student-modal-details">

                  <p>
                    <strong>Phone:</strong>{" "}
                    {selectedStudent.phone}
                  </p>

                  <p>
                    <strong>Education:</strong>{" "}
                    {selectedStudent.education}
                  </p>

                  <p>
                    <strong>Institution:</strong>{" "}
                    {selectedStudent.institution}
                  </p>

                  <p>
                    <strong>State:</strong>{" "}
                    {selectedStudent.state}
                  </p>

                  <p>
                    <strong>Status:</strong>{" "}
                    {selectedStudent.status}
                  </p>

                </div>

                <button
                  className="student-modal-close-btn"
                  onClick={() =>
                    toggleStudentStatus(selectedStudent)
                  }
                  disabled={
                    updatingId !== null ||
                    selectedStudent.status === "Unknown"
                  }
                >
                  {updatingId === selectedStudent.id
                    ? "Updating..."
                    : selectedStudent.status === "Active"
                    ? "Deactivate Account"
                    : "Activate Account"}
                </button>
              </>
            )}

            <button
              className="student-modal-close-btn"
              onClick={closeStudentDetails}
            >
              Close
            </button>

          </div>
        </div>
      )}

    </div>
  );
}

export default ManageStudents;