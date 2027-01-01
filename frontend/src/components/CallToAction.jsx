
import { ArrowRight } from "lucide-react";

function CallToAction() {
  return (
    <section className="cta-section">
      <div>
        <h2>Your next opportunity is waiting.</h2>
        <p>
          Create your free student profile and see what matches today.
        </p>
      </div>

      <a href="/register" className="cta-button">
        Get started free <ArrowRight size={19} />
      </a>
    </section>
  );
}

export default CallToAction;
