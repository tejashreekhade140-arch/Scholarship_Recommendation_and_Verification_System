    import "./DeadlineReminder.css";
    import { useEffect } from "react";
    import {
    X,
    CalendarDays,
    GraduationCap
    } from "lucide-react";

    function DeadlineReminder({
    isOpen,
    onClose,
    onViewDetails,
    onGoToSaved
    }) {
    const scholarships = [
        {
        id: 1,
        name: "HDFC Bank Parivartan ECSS",
        provider: "HDFC Bank",
        deadline: "2027-01-15",
        status: "Scheduled"
        },
        {
        id: 2,
        name: "Central Sector Scholarship",
        provider: "Ministry of Education, Government of India",
        deadline: "2026-12-31",
        status: "Sent"
        }
    ];

    useEffect(() => {
        if (!isOpen) return;

        const handleEscape = (event) => {
        if (event.key === "Escape") {
            onClose();
        }
        };

        document.addEventListener("keydown", handleEscape);

        return () => {
        document.removeEventListener("keydown", handleEscape);
        };
    }, [isOpen, onClose]);

    if (!isOpen) return null;

    const getDaysRemaining = (deadline) => {
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        const target = new Date(`${deadline}T00:00:00`);
        const difference = target - today;

        return Math.ceil(difference / (1000 * 60 * 60 * 24));
    };

    return (
        <div
        className="deadline-overlay"
        onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
            onClose();
            }
        }}
        >
        <div
            className="deadline-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="deadline-title"
        >
            <div className="deadline-header">
            <div>
                <span className="deadline-eyebrow">
                DEADLINE REMINDERS
                </span>

                <h2 id="deadline-title">
                Upcoming scholarship deadlines
                </h2>

                <p>
                Saved scholarships and 100% profile matches
                </p>
            </div>

            <button
                className="deadline-close-icon"
                onClick={onClose}
                aria-label="Close reminders"
            >
                <X size={22} />
            </button>
            </div>

            <div className="deadline-list">
            {scholarships.map((scholarship) => {
                const days = getDaysRemaining(scholarship.deadline);

                return (
                <div
                    className="deadline-item"
                    key={scholarship.id}
                >
                    <div className="deadline-avatar">
                    <GraduationCap size={23} />
                    </div>

                    <div className="deadline-info">
                    <h3>{scholarship.name}</h3>

                    <p>{scholarship.provider}</p>

                    <div className="deadline-date">
                        <CalendarDays size={15} />

                        <span>
                        {new Date(
                            `${scholarship.deadline}T00:00:00`
                        ).toLocaleDateString("en-IN", {
                            day: "2-digit",
                            month: "short",
                            year: "numeric"
                        })}
                        </span>

                        <span>·</span>

                        <span>
                        {days < 0
                            ? "Deadline passed"
                            : days === 0
                            ? "Due today"
                            : `${days} days remaining`}
                        </span>
                    </div>
                    </div>

                    <span
                    className={`deadline-status ${
                        scholarship.status.toLowerCase()
                    }`}
                    >
                    {scholarship.status}
                    </span>

                    <button
                    className="deadline-details-btn"
                    onClick={() => onViewDetails(scholarship)}
                    >
                    View details
                    </button>
                </div>
                );
            })}
            </div>

            <div className="deadline-footer">
            <button
                className="deadline-close-btn"
                onClick={onClose}
            >
                Close
            </button>

            <button
                className="deadline-saved-btn"
                onClick={onGoToSaved}
            >
                Go to saved scholarships
            </button>
            </div>
        </div>
        </div>
    );
    }

    export default DeadlineReminder;
