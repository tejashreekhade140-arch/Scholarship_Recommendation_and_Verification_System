
import {
  ArrowRight,
  ShieldCheck,
  CircleCheck,
  Bell,
  Award
} from "lucide-react";

import { Link } from "react-router-dom";

function Hero() {
  return (
    <section className="hero" id="home">

      <div className="hero-content">

        <span className="hero-label">
          Built for ambitious students
        </span>

        <h1>
          Find the scholarships
          <br />
          that <span>match your future.</span>
        </h1>

        <p className="hero-description">
          ScholarSpot turns complex eligibility rules into clear,
          personalized opportunities—so you can focus on building
          your future.
        </p>

        <div className="hero-buttons">

          <Link to="/register" className="primary-btn">
            Find my scholarships <ArrowRight size={19} />
          </Link>

          <Link to="/login" className="secondary-btn">
            Explore scholarships
          </Link>

        </div>

        <div className="hero-benefits">
          <span><ShieldCheck /> Verified sources</span>
          <span><CircleCheck /> Clear eligibility</span>
          <span><Bell /> Timely reminders</span>
        </div>

      </div>

      <div className="hero-visual">

        <div className="hero-circle"></div>
        <div className="small-circle"></div>
        <div className="yellow-circle"></div>

        <div className="student-illustration">
          <div className="student-hair"></div>
          <div className="student-face"></div>
          <div className="student-body">
            <div className="student-collar"></div>
            <div className="student-book"></div>
          </div>
        </div>

        <div className="match-card">
          <span className="match-icon"><Award /></span>
          <div>
            <small>New match found</small>
            <strong>92% match</strong>
          </div>
        </div>

        <div className="eligibility-card">
          <span className="check-icon"><CircleCheck /></span>
          <div>
            <small>Eligibility</small>
            <strong>4 criteria passed</strong>
          </div>
        </div>

      </div>

    </section>
  );
}

export default Hero;
