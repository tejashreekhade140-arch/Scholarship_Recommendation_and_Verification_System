
import { Award } from "lucide-react";

function Navbar() {
  return (
    <nav className="navbar">
      <a href="#home" className="brand">
        <span className="brand-icon">
          <Award size={29} />
        </span>
        <span>Scholar<span className="brand-green">Spot</span></span>
      </a>

      <div className="nav-links">
        <a href="#home">Home</a>
        <a href="#features">Explore Scholarships</a>
        <a href="#how-it-works">How It Works</a>
        <a href="#about">About</a>
      </div>

      <div className="nav-actions">
        <a href="/login" className="login-link">Log in</a>
        <a href="/register" className="create-btn">
          Create account
        </a>
      </div>
    </nav>
  );
}

export default Navbar;
