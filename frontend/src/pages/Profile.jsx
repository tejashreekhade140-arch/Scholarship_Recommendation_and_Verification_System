
import { useEffect, useState } from "react";

import {
  Pencil,
  ShieldCheck,
  GraduationCap,
  Wallet,
  Save,
  UserRound,
  AlertCircle,
} from "lucide-react";

import api from "../api/axios";
import "./Profile.css";

const emptyProfile = {
  fullName: "",
  dateOfBirth: "",
  email: "",
  category: "",
  domicileState: "",
  accountRole: "Student",
  course: "",
  specialization: "",
  academicScore: "",
  annualIncome: "",
};

const MISSING_PROFILE_MESSAGE =
  "Student profile not found. Please create your profile.";

function formatInputDate(value) {
  if (!value) return "";

  const date = String(value);

  return /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : "";
}

function getUserData(data) {
  return data?.user || data || {};
}

function getProfileData(data) {
  return data?.profile || data || {};
}

// Extract actual Django validation messages.
function getBackendError(data) {
  if (!data) {
    return "Unable to save your profile. Please try again.";
  }

  if (typeof data === "string") {
    return data;
  }

  if (Array.isArray(data)) {
    return data.map(getBackendError).join(" ");
  }

  if (typeof data === "object") {
    const messages = Object.entries(data).map(([field, value]) => {
      const fieldName =
        field === "non_field_errors" || field === "detail"
          ? ""
          : `${field.replaceAll("_", " ")}: `;

      return `${fieldName}${getBackendError(value)}`;
    });

    return messages.filter(Boolean).join(" ");
  }

  return "Unable to save your profile. Please check your details.";
}

function ProfileField({
  label,
  name,
  value,
  onChange,
  isEditing,
  locked = false,
  type = "text",
  required = false,
  min,
  max,
  step,
}) {
  return (
    <div className="profile-field">
      <label htmlFor={name}>
        {label}
        {required && <span className="required"> Required</span>}
      </label>

      <input
        id={name}
        name={name}
        type={type}
        value={value ?? ""}
        onChange={onChange}
        readOnly={!isEditing || locked}
        required={required}
        min={min}
        max={max}
        step={step}
        placeholder="Add this information"
        className={required && !String(value ?? "").trim() ? "missing-field" : ""}
      />
    </div>
  );
}

function Profile() {
  const [profile, setProfile] = useState(emptyProfile);
  const [originalProfile, setOriginalProfile] = useState(emptyProfile);

  const [isEditing, setIsEditing] = useState(false);
  const [hasProfile, setHasProfile] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  // LOAD REGISTERED USER AND STUDENT PROFILE
  useEffect(() => {
    let active = true;

    const fetchProfile = async () => {
      setLoading(true);
      setError("");

      try {
        // Step 1: Fetch registered account information.
        const userResponse = await api.get("auth/me/");
        const userData = getUserData(userResponse.data);

        // Step 2: Fetch student profile.
        let profileData = {};
        let profileExists = true;

        try {
          const profileResponse = await api.get(
            "auth/student-profile/"
          );

          profileData = getProfileData(profileResponse.data);
        } catch (profileError) {
          const status = profileError.response?.status;
          const backendMessage =
            profileError.response?.data?.detail ||
            profileError.response?.data?.message;

          // Only the verified missing-profile response means
          // the student needs to create a profile.
          if (
            status === 404 &&
            backendMessage === MISSING_PROFILE_MESSAGE
          ) {
            profileExists = false;
            profileData = {};
          } else {
            throw profileError;
          }
        }

        if (!active) return;

        const loadedProfile = {
          fullName:
            userData.name ||
            userData.full_name ||
            [
              userData.first_name,
              userData.last_name,
            ]
              .filter(Boolean)
              .join(" ") ||
            "",

          email: userData.email || "",

          accountRole: userData.role || "Student",

          dateOfBirth: formatInputDate(profileData.dob),

          category: profileData.category ?? "",

          domicileState: profileData.domicile_state ?? "",

          course: profileData.course ?? "",

          specialization: profileData.specialization ?? "",

          academicScore: profileData.academic_score ?? "",

          annualIncome: profileData.family_income ?? "",
        };

        setProfile(loadedProfile);
        setOriginalProfile(loadedProfile);
        setHasProfile(profileExists);

        // A new profile should open in editing mode.
        if (!profileExists) {
          setIsEditing(true);
        }
      } catch (err) {
        if (!active) return;

        console.error("Profile loading error:", err);

        setError(
          getBackendError(
            err.response?.data ||
            "Unable to load your profile. Please try again."
          )
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    fetchProfile();

    return () => {
      active = false;
    };
  }, []);

  // PROFILE INITIALS
  const initials = profile.fullName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase() || "")
    .join("");

  // HANDLE INPUT CHANGES
  const handleChange = (e) => {
    const { name, value } = e.target;

    setProfile((prev) => ({
      ...prev,
      [name]: value,
    }));

    setMessage("");
    setError("");
  };

  // CANCEL EDITING
  const handleCancel = () => {
    setProfile(originalProfile);
    setIsEditing(false);
    setMessage("");
    setError("");
  };

  // SAVE PROFILE
  const handleSave = async (e) => {
    e.preventDefault();

    setSaving(true);
    setError("");
    setMessage("");

    // Frontend validation for required backend fields.
    if (!profile.course.trim()) {
      setError("Course is required.");
      setSaving(false);
      return;
    }

    if (!profile.category.trim()) {
      setError("Category is required.");
      setSaving(false);
      return;
    }

    if (!profile.domicileState.trim()) {
      setError("Domicile state is required.");
      setSaving(false);
      return;
    }

    if (
      profile.annualIncome === "" ||
      !Number.isFinite(Number(profile.annualIncome)) ||
      Number(profile.annualIncome) < 0
    ) {
      setError("Please enter a valid annual family income.");
      setSaving(false);
      return;
    }

    if (
      profile.academicScore === "" ||
      !Number.isFinite(Number(profile.academicScore)) ||
      Number(profile.academicScore) < 0 ||
      Number(profile.academicScore) > 100
    ) {
      setError("Academic score must be between 0 and 100.");
      setSaving(false);
      return;
    }

    // Exact StudentProfileSerializer field names.
    // Do not include registered user information here.
    const payload = {
      dob: profile.dateOfBirth || null,
      course: profile.course.trim(),
      specialization: profile.specialization.trim() || null,
      category: profile.category.trim(),
      family_income: profile.annualIncome,
      domicile_state: profile.domicileState.trim(),
      academic_score: profile.academicScore,
    };

    try {
      let response;

      // POST for first-time profile creation.
      // PUT for an existing profile.
      if (hasProfile) {
        response = await api.put(
          "auth/student-profile/",
          payload
        );
      } else {
        response = await api.post(
          "auth/student-profile/",
          payload
        );
      }

      // Both successful responses contain a nested profile.
      const returnedData = response.data?.profile;

      if (!returnedData) {
        throw new Error(
          "The server response did not contain the saved profile."
        );
      }

      const updatedProfile = {
        ...profile,

        dateOfBirth: formatInputDate(returnedData.dob),

        course: returnedData.course ?? "",

        specialization: returnedData.specialization ?? "",

        category: returnedData.category ?? "",

        annualIncome: returnedData.family_income ?? "",

        domicileState: returnedData.domicile_state ?? "",

        academicScore: returnedData.academic_score ?? "",
      };

      // Update frontend state using actual backend response.
      setProfile(updatedProfile);
      setOriginalProfile(updatedProfile);

      setHasProfile(true);
      setIsEditing(false);

      setMessage(
        response.data?.message ||
          (response.status === 201
            ? "Profile created successfully!"
            : "Profile updated successfully!")
      );

      // Notify other frontend components that profile data changed.
      window.dispatchEvent(
        new CustomEvent("scholarspot:profile-updated")
      );
    } catch (err) {
      console.error("Profile saving error:", err);

      const backendErrors = err.response?.data;

      if (backendErrors) {
        setError(getBackendError(backendErrors));
      } else {
        setError(
          err.message ||
            "Unable to save your profile. Please try again."
        );
      }
    } finally {
      setSaving(false);
    }
  };

  // LOADING SCREEN
  if (loading) {
    return (
      <div className="profile-page">
        <div className="profile-content">
          <p>Loading your profile...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="profile-page">
      <div className="profile-content">

        {/* PAGE HEADING */}

        <div className="profile-heading">
          <div>
            <span>YOUR PROFILE</span>

            <h1>Profile information</h1>

            <p>
              Keep your details current for accurate
              eligibility checks.
            </p>
          </div>

          <button
            className="edit-profile-btn"
            type="button"
            onClick={() => {
              if (isEditing) {
                handleCancel();
              } else {
                setIsEditing(true);
                setMessage("");
                setError("");
              }
            }}
            disabled={saving}
          >
            {isEditing ? "Cancel editing" : "Edit profile"}
            <Pencil size={18} />
          </button>
        </div>

        {message && (
          <p className="profile-message" role="status">
            {message}
          </p>
        )}

        {error && (
          <p className="profile-error-message" role="alert">
            <AlertCircle size={17} />
            {error}
          </p>
        )}

        <div className="profile-layout">

          {/* PROFILE SUMMARY */}

          <aside className="profile-summary">

            <div className="profile-avatar">
              {initials || "S"}
            </div>

            <h2>
              {profile.fullName || "Student"}
            </h2>

            <p>
              {profile.email || "Email not available"}
            </p>

            <span className="student-badge">
              {profile.accountRole}
            </span>

            <hr />

            <a href="#personal-information">
              Personal information
            </a>

            <a href="#academic-information">
              Academic information
            </a>

            <a href="#financial-information">
              Financial information
            </a>

            <div className="privacy-box">
              <ShieldCheck size={19} />

              <div>
                <strong>Your privacy matters</strong>

                <p>
                  Your profile is used for recommendation
                  and eligibility guidance.
                </p>
              </div>
            </div>

          </aside>

          {/* PROFILE DETAILS */}

          <form
            className="profile-details"
            onSubmit={handleSave}
          >

            {/* PERSONAL INFORMATION */}

            <section
              className="profile-card"
              id="personal-information"
            >
              <div className="section-heading">
                <div>
                  <h2>Personal information</h2>
                  <p>Your identity and contact details</p>
                </div>

                <UserRound />
              </div>

              <div className="profile-fields">

                <ProfileField
                  label="Full name"
                  name="fullName"
                  value={profile.fullName}
                  onChange={handleChange}
                  isEditing={isEditing}
                  locked
                />

                <ProfileField
                  label="Date of birth"
                  name="dateOfBirth"
                  value={profile.dateOfBirth}
                  onChange={handleChange}
                  isEditing={isEditing}
                  type="date"
                />

                <ProfileField
                  label="Email address"
                  name="email"
                  value={profile.email}
                  onChange={handleChange}
                  isEditing={isEditing}
                  locked
                />

                <ProfileField
                  label="Category"
                  name="category"
                  value={profile.category}
                  onChange={handleChange}
                  isEditing={isEditing}
                  required
                />

                <ProfileField
                  label="Domicile state"
                  name="domicileState"
                  value={profile.domicileState}
                  onChange={handleChange}
                  isEditing={isEditing}
                  required
                />

                <ProfileField
                  label="Account role"
                  name="accountRole"
                  value={profile.accountRole}
                  onChange={handleChange}
                  isEditing={isEditing}
                  locked
                />

              </div>
            </section>

            {/* ACADEMIC INFORMATION */}

            <section
              className="profile-card"
              id="academic-information"
            >
              <div className="section-heading">
                <div>
                  <h2>Academic information</h2>
                  <p>Your current education details</p>
                </div>

                <GraduationCap />
              </div>

              <div className="profile-fields">

                <ProfileField
                  label="Course"
                  name="course"
                  value={profile.course}
                  onChange={handleChange}
                  isEditing={isEditing}
                  required
                />

                <ProfileField
                  label="Specialization"
                  name="specialization"
                  value={profile.specialization}
                  onChange={handleChange}
                  isEditing={isEditing}
                />

                <ProfileField
                  label="Academic score"
                  name="academicScore"
                  value={profile.academicScore}
                  onChange={handleChange}
                  isEditing={isEditing}
                  type="number"
                  min="0"
                  max="100"
                  step="0.01"
                  required
                />

              </div>
            </section>

            {/* FINANCIAL INFORMATION */}

            <section
              className="profile-card"
              id="financial-information"
            >
              <div className="section-heading">
                <div>
                  <h2>Financial information</h2>
                  <p>Used for eligibility comparison</p>
                </div>

                <Wallet />
              </div>

              <ProfileField
                label="Annual family income (₹)"
                name="annualIncome"
                value={profile.annualIncome}
                onChange={handleChange}
                isEditing={isEditing}
                type="number"
                min="0"
                step="0.01"
                required
              />

              <p className="income-caption">
                Current value: ₹
                {profile.annualIncome === ""
                  ? "Not provided"
                  : Number(profile.annualIncome).toLocaleString("en-IN")}
              </p>

            </section>

            {/* SAVE AND CANCEL BUTTONS */}

            {isEditing && (
              <div className="profile-actions">

                <button
                  type="button"
                  className="cancel-btn"
                  onClick={handleCancel}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="save-btn"
                  disabled={saving}
                >
                  <Save size={17} />

                  {saving ? "Saving..." : "Save changes"}
                </button>

              </div>
            )}

          </form>
        </div>
      </div>
    </div>
  );
}

export default Profile;
