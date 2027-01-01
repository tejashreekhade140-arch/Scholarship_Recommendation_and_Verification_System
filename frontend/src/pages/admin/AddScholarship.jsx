
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import {
  ArrowLeft,
  Save,
  AlertCircle,
  CheckCircle,
  LoaderCircle,
} from "lucide-react";

import api from "../../api/axios";
import "./AddScholarship.css";

function formatDate(value) {
  if (!value) return "";
  return String(value).slice(0, 10);
}

function getErrorMessage(error) {
  const responseData = error.response?.data;

  if (typeof responseData === "string") {
    return responseData;
  }

  if (responseData && typeof responseData === "object") {
    if (responseData.detail) return responseData.detail;
    if (responseData.message) return responseData.message;

    return Object.entries(responseData)
      .map(([field, value]) => {
        const message = Array.isArray(value)
          ? value.join(", ")
          : typeof value === "object" && value !== null
            ? JSON.stringify(value)
            : String(value);

        return `${field.replaceAll("_", " ")}: ${message}`;
      })
      .join("\n");
  }

  return "Unable to connect to the server. Please try again.";
}

function AddScholarship() {
  const navigate = useNavigate();
  const location = useLocation();

  const existingScholarship = location.state?.scholarship;
  const isEditing = Boolean(existingScholarship);

  const scholarshipId =
    existingScholarship?.scholarship_id ??
    existingScholarship?.id;

  const [formData, setFormData] = useState({
    name:
      existingScholarship?.name ||
      existingScholarship?.scholarship_name ||
      "",
    provider:
      existingScholarship?.provider ||
      existingScholarship?.provider_name ||
      "",
    type:
      existingScholarship?.type ||
      existingScholarship?.scholarship_type ||
      "Government",
    category:
      existingScholarship?.category ||
      "Merit Based",
    level:
      existingScholarship?.level ||
      existingScholarship?.eligible_course ||
      "",
    amount: existingScholarship?.amount ?? "",
    description: existingScholarship?.description || "",
    minimumPercentage:
      existingScholarship?.minimumPercentage ??
      existingScholarship?.minimum_percentage ??
      "",
    incomeLimit:
      existingScholarship?.incomeLimit ??
      existingScholarship?.income_limit ??
      "",
    eligibleCategory:
      existingScholarship?.eligibleCategory ||
      existingScholarship?.applicable_category ||
      "All Categories",
    state:
      existingScholarship?.state ||
      existingScholarship?.domicile_state ||
      "",
    startDate: formatDate(
      existingScholarship?.startDate ||
      existingScholarship?.start_date
    ),
    deadline: formatDate(existingScholarship?.deadline),
    applicationUrl:
      existingScholarship?.applicationUrl ||
      existingScholarship?.official_app_url ||
      "",
    documents: existingScholarship?.documents || "",
    status:
      existingScholarship?.status ||
      existingScholarship?.scholarship_status ||
      "Pending",
  });

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleChange = (event) => {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));

    if (error) setError("");
    if (success) setSuccess("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (saving) return;

    setError("");
    setSuccess("");

    if (isEditing && !scholarshipId) {
      setError(
        "Scholarship ID is missing. Cannot update this record."
      );
      return;
    }

    // Validate percentage.
    if (formData.minimumPercentage !== "") {
      const percentage = Number(formData.minimumPercentage);

      if (
        !Number.isFinite(percentage) ||
        percentage < 0 ||
        percentage > 100
      ) {
        setError("Minimum percentage must be between 0 and 100.");
        return;
      }
    }

    // Validate income limit.
    if (formData.incomeLimit !== "") {
      const income = Number(formData.incomeLimit);

      if (!Number.isFinite(income) || income < 0) {
        setError("Annual family income limit cannot be negative.");
        return;
      }
    }

    // Validate scholarship amount.
    const amount = Number(formData.amount);

    if (!Number.isFinite(amount) || amount < 0) {
      setError("Please enter a valid scholarship amount.");
      return;
    }

    // Validate application URL.
    if (formData.applicationUrl.trim()) {
      try {
        const url = new URL(formData.applicationUrl.trim());

        if (!["http:", "https:"].includes(url.protocol)) {
          setError("Please enter a valid HTTP or HTTPS application URL.");
          return;
        }
      } catch {
        setError("Please enter a valid application URL.");
        return;
      }
    }

    // Send only the backend fields already established
    // for this scholarship serializer.
    const payload = {
      scholarship_name: formData.name.trim(),
      provider_name: formData.provider.trim(),
      description: formData.description.trim(),
      applicable_category:
        formData.eligibleCategory === "All Categories"
          ? "All"
          : formData.eligibleCategory,
      amount: formData.amount,
      deadline: formData.deadline,
      income_limit: formData.incomeLimit || null,
      eligible_course: formData.level.trim(),
      official_app_url: formData.applicationUrl.trim(),
    };

    try {
      setSaving(true);

      if (isEditing) {
        await api.put(
          `scholarships/${scholarshipId}/update/`,
          payload
        );

        setSuccess("Scholarship updated successfully.");
      } else {
        await api.post(
          "scholarships/create/",
          payload
        );

        setSuccess("Scholarship added successfully.");
      }

      navigate("/admin/scholarships", {
        state: {
          message: isEditing
            ? "Scholarship updated successfully."
            : "Scholarship added successfully.",
        },
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="add-scholarship-page">

      {/* Heading */}
      <div className="add-scholarship-heading">
        <div>
          <button
            type="button"
            className="back-to-scholarships"
            onClick={() => navigate("/admin/scholarships")}
            disabled={saving}
          >
            <ArrowLeft size={17} />
            Back to Scholarships
          </button>

          <h1>
            {isEditing ? "Edit Scholarship" : "Add Scholarship"}
          </h1>

          <p>
            Enter the scholarship information and eligibility requirements.
          </p>
        </div>
      </div>

      {/* API Messages */}
      {error && (
        <div
          role="alert"
          style={{
            color: "#dc2626",
            marginBottom: "16px",
          }}
        >
          <AlertCircle size={18} />
          <pre style={{ whiteSpace: "pre-wrap" }}>{error}</pre>
        </div>
      )}

      {success && (
        <div
          role="status"
          style={{
            color: "#15803d",
            marginBottom: "16px",
          }}
        >
          <CheckCircle size={18} />
          {success}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="add-scholarship-form"
      >

        {/* Section 1 */}
        <section className="scholarship-form-section">
          <div className="form-section-heading">
            <h2>01. Basic Information</h2>
            <p>Enter the main scholarship details.</p>
          </div>

          <div className="scholarship-form-grid">

            <div className="form-group full-width">
              <label>Scholarship Name *</label>
              <input
                type="text"
                name="name"
                value={formData.name}
                onChange={handleChange}
                placeholder="Enter scholarship name"
                required
                maxLength={255}
              />
            </div>

            <div className="form-group">
              <label>Provider Name *</label>
              <input
                type="text"
                name="provider"
                value={formData.provider}
                onChange={handleChange}
                placeholder="Enter organisation name"
                required
              />
            </div>

            <div className="form-group">
              <label>Provider Type *</label>
              <select
                name="type"
                value={formData.type}
                onChange={handleChange}
                required
              >
                <option value="Government">Government</option>
                <option value="Private">Private</option>
              </select>
            </div>

            <div className="form-group">
              <label>Scholarship Category *</label>
              <select
                name="category"
                value={formData.category}
                onChange={handleChange}
                required
              >
                <option value="Merit Based">Merit Based</option>
                <option value="Need Based">Need Based</option>
                <option value="Sports">Sports</option>
                <option value="Disability">Disability</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div className="form-group">
              <label>Education Level / Eligible Course *</label>
              <input
                type="text"
                name="level"
                value={formData.level}
                onChange={handleChange}
                placeholder="e.g. Undergraduate, MCA, Postgraduate"
                required
              />
            </div>

            <div className="form-group full-width">
              <label>Description *</label>
              <textarea
                name="description"
                value={formData.description}
                onChange={handleChange}
                placeholder="Describe the scholarship..."
                rows="4"
                required
              />
            </div>

          </div>
        </section>

        {/* Section 2 */}
        <section className="scholarship-form-section">
          <div className="form-section-heading">
            <h2>02. Eligibility Criteria</h2>
            <p>Define which students can apply.</p>
          </div>

          <div className="scholarship-form-grid">

            <div className="form-group">
              <label>Minimum Percentage (%)</label>
              <input
                type="number"
                name="minimumPercentage"
                value={formData.minimumPercentage}
                onChange={handleChange}
                placeholder="e.g. 60"
                min="0"
                max="100"
              />
            </div>

            <div className="form-group">
              <label>Annual Family Income Limit (₹)</label>
              <input
                type="number"
                name="incomeLimit"
                value={formData.incomeLimit}
                onChange={handleChange}
                placeholder="e.g. 250000"
                min="0"
              />
            </div>

            <div className="form-group">
              <label>Eligible Category</label>
              <select
                name="eligibleCategory"
                value={formData.eligibleCategory}
                onChange={handleChange}
              >
                <option value="All Categories">All Categories</option>
                <option value="General">General</option>
                <option value="SC">SC</option>
                <option value="ST">ST</option>
                <option value="OBC">OBC</option>
                <option value="EWS">EWS</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div className="form-group">
              <label>State / Domicile</label>
              <input
                type="text"
                name="state"
                value={formData.state}
                onChange={handleChange}
                placeholder="e.g. Maharashtra or All India"
              />
            </div>

          </div>
        </section>

        {/* Section 3 */}
        <section className="scholarship-form-section">
          <div className="form-section-heading">
            <h2>03. Financial Details</h2>
            <p>Specify the financial assistance provided.</p>
          </div>

          <div className="scholarship-form-grid">
            <div className="form-group">
              <label>Scholarship Amount *</label>
              <input
                type="number"
                name="amount"
                value={formData.amount}
                onChange={handleChange}
                placeholder="e.g. 20000"
                min="0"
                required
              />
            </div>
          </div>
        </section>

        {/* Section 4 */}
        <section className="scholarship-form-section">
          <div className="form-section-heading">
            <h2>04. Application Details</h2>
            <p>Provide the application dates and official link.</p>
          </div>

          <div className="scholarship-form-grid">

            <div className="form-group">
              <label>Application Start Date</label>
              <input
                type="date"
                name="startDate"
                value={formData.startDate}
                onChange={handleChange}
              />
            </div>

            <div className="form-group">
              <label>Application Deadline *</label>
              <input
                type="date"
                name="deadline"
                value={formData.deadline}
                onChange={handleChange}
                required
              />
            </div>

            <div className="form-group full-width">
              <label>Official Application URL</label>
              <input
                type="url"
                name="applicationUrl"
                value={formData.applicationUrl}
                onChange={handleChange}
                placeholder="https://example.com"
              />
            </div>

            <div className="form-group full-width">
              <label>Required Documents</label>
              <textarea
                name="documents"
                value={formData.documents}
                onChange={handleChange}
                placeholder="Example: Income certificate, marksheet, domicile certificate..."
                rows="3"
              />
            </div>

          </div>
        </section>

        {/* Section 5 */}
        <section className="scholarship-form-section">
          <div className="form-section-heading">
            <h2>05. Publishing</h2>
            <p>Choose the scholarship's current status.</p>
          </div>

          <div className="form-group">
            <label>Scholarship Status</label>
            <select
              name="status"
              value={formData.status}
              onChange={handleChange}
            >
              <option value="Pending">Pending Verification</option>
              <option value="Active">Active</option>
              <option value="Expired">Expired</option>
            </select>
          </div>
        </section>

        {/* Form Actions */}
        <div className="scholarship-form-actions">
          <button
            type="button"
            className="cancel-scholarship-btn"
            onClick={() => navigate("/admin/scholarships")}
            disabled={saving}
          >
            Cancel
          </button>

          <button
            type="submit"
            className="save-scholarship-btn"
            disabled={saving}
          >
            {saving ? (
              <>
                <LoaderCircle size={18} />
                Saving...
              </>
            ) : (
              <>
                <Save size={18} />
                {isEditing
                  ? "Update Scholarship"
                  : "Save Scholarship"}
              </>
            )}
          </button>
        </div>

      </form>
    </div>
  );
}

export default AddScholarship;
