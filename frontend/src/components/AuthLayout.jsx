
import { Award } from "lucide-react";
import { Link } from "react-router-dom";
import "../Auth.css";

function AuthLayout({ children, page }) {
  const isSimpleAuth =
    page === "register" ||
    page === "login" ||
    page === "forgot-password";

  return (
    <div className={`auth-container ${isSimpleAuth ? "register-only" : ""}`}>

      {!isSimpleAuth && (
        <section className="auth-left">
          <div className="auth-brand">
            <Award size={32} />
            <span>ScholarSpot</span>
          </div>

          <div className="auth-left-content">
            <h1>
              Build your future with the right opportunity.
            </h1>

            <p>
              Join students who use ScholarSpot to discover,
              understand, and track scholarships that fit their profile.
            </p>
          </div>

          <div className="auth-testimonial">
            <div className="testimonial-stars">★★★★★</div>

            <p>
              "The eligibility breakdown helped me understand
              exactly what I needed to complete before applying."
            </p>

            <h4>Priya Sharma</h4>
            <span>MCA Student, Pune</span>
          </div>
        </section>
      )}

      <section className="auth-right">

        <Link to="/" className="back-home">
          ← Back to Home
        </Link>

        <div className="auth-form-wrapper">
          {children}
        </div>

      </section>

    </div>
  );
}

export default AuthLayout;
