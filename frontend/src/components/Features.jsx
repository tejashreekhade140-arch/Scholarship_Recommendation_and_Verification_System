
import { Sparkles, ShieldCheck, Bell } from "lucide-react";
import "./Features.css";
const features = [
  {
    icon: <Sparkles />,
    title: "Personalized recommendations",
    description:
      "Discover opportunities ranked by how closely they align with your academic and personal profile.",
    color: "blue"
  },
  {
    icon: <ShieldCheck />,
    title: "Eligibility verification",
    description:
      "Understand every criterion with a clear pass, fail, or missing-information explanation.",
    color: "green"
  },
  {
    icon: <Bell />,
    title: "Smart deadline reminders",
    description:
      "Stay ahead with reliable reminders at 7 days and 2 days before each deadline.",
    color: "yellow"
  }
];

function Features() {
  return (
    <section className="features-section" id="features">

      <div className="section-heading">
        <span>WHY SCHOLARSPOT</span>

        <h2>One place. Every opportunity.</h2>

        <p>
          We make scholarship discovery understandable,
          personal, and actionable.
        </p>
      </div>

      <div className="features-grid">

        {features.map((feature, index) => (
          <div className="feature-card" key={index}>

            <div className={`feature-icon ${feature.color}`}>
              {feature.icon}
            </div>

            <h3>{feature.title}</h3>

            <p>{feature.description}</p>

          </div>
        ))}

      </div>
    </section>
  );
}

export default Features;
