
import { Award } from "lucide-react";

function Footer() {
  return (
    <footer className="footer" id="about">

      <div className="footer-content">

        <div className="footer-brand">
          <a href="#home" className="brand">
            <span className="brand-icon footer-logo">
              <Award size={29} />
            </span>
            <span>Scholar<span className="brand-green">Spot</span></span>
          </a>

          <p>
            Making scholarship discovery simpler and more
            transparent for every student.
          </p>
        </div>

        <div className="footer-column">
          <h4>Platform</h4>
          <a href="/scholarships">Explore</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
        </div>

        <div className="footer-column">
          <h4>Support</h4>
          <a href="#about">Help centre</a>
          <a href="mailto:support@example.com">Contact us</a>
          <a href="#about">Privacy</a>
        </div>

      </div>

      <div className="footer-bottom">
        © 2026 ScholarSpot. MCA academic project.
      </div>

    </footer>
  );
}

export default Footer;
