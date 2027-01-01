
import { UserRound, CircleCheck, Search, CalendarDays } from "lucide-react";

const steps = [
  {
    number: "01",
    icon: <UserRound />,
    title: "Create your profile",
    description: "Tell us about your academics, category, and goals."
  },
  {
    number: "02",
    icon: <CircleCheck />,
    title: "Check eligibility",
    description: "See how your profile compares with each criterion."
  },
  {
    number: "03",
    icon: <Search />,
    title: "Discover scholarships",
    description: "Explore ranked opportunities tailored to you."
  },
  {
    number: "04",
    icon: <CalendarDays />,
    title: "Track deadlines",
    description: "Stay organized with scheduled reminders."
  }
];

function HowItWorks() {
  return (
    <section className="how-section" id="how-it-works">

      <div className="section-heading">
        <span>HOW IT WORKS</span>
        <h2>Your path to the right scholarship</h2>
      </div>

      <div className="steps-grid">

        {steps.map((step, index) => (
          <div className="step-card" key={index}>

            <span className="step-number">{step.number}</span>

            <div className="step-icon">
              {step.icon}
            </div>

            <h3>{step.title}</h3>
            <p>{step.description}</p>

          </div>
        ))}

      </div>
    </section>
  );
}

export default HowItWorks;
