
import { BrowserRouter, Routes, Route } from "react-router-dom";

import "./App.css";

// Authentication
import AuthRedirect from "./components/AuthRedirect";

// Admin components
import AdminLayout from "./layouts/AdminLayout";
import AdminDashboard from "./pages/admin/AdminDashboard";
import ManageScholarships from "./pages/admin/ManageScholarships";
import AddScholarship from "./pages/admin/AddScholarship";
import ManageStudents from "./pages/admin/ManageStudents";
import ManageApplications from "./pages/admin/ManageApplications";
import AdminSettings from "./pages/admin/AdminSettings";
import AdminReports from "./pages/admin/AdminReports";
import AdminNotifications from "./pages/admin/AdminNotifications";

// Landing page components
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import Features from "./components/Features";
import HowItWorks from "./components/HowItWorks";
import CallToAction from "./components/CallToAction";
import Footer from "./components/Footer";

// Student page components
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ForgotPassword from "./pages/ForgotPassword";
import Profile from "./pages/Profile";
import ExploreScholarships from "./pages/ExploreScholarships";
import RecommendedScholarships from "./pages/RecommendedScholarships";
import SavedScholarships from "./pages/SavedScholarships";
import EligibilityAnalysis from "./pages/EligibilityAnalysis";
import ScholarshipDetails from "./pages/ScholarshipDetails";
import Settings from "./pages/Settings";
import Reminders from "./pages/Reminders";

// Layout components
import StudentLayout from "./layouts/StudentLayout";

// Home page
function Home() {
  return (
    <>
      <Navbar />

      <main>
        <Hero />
        <Features />
        <HowItWorks />
        <CallToAction />
      </main>

      <Footer />
    </>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* ADMIN PORTAL */}
        <Route element={<AdminLayout />}>

          <Route
            path="/admin/dashboard"
            element={<AdminDashboard />}
          />

          <Route
            path="/admin/scholarships"
            element={<ManageScholarships />}
          />

          <Route
            path="/admin/scholarships/add"
            element={<AddScholarship />}
          />

          <Route
            path="/admin/students"
            element={<ManageStudents />}
          />

          {/* IMPORTED SCHOLARSHIP REVIEW */}
          <Route
            path="/admin/imports"
            element={<ManageApplications />}
          />

          <Route
            path="/admin/settings"
            element={<AdminSettings />}
          />

          <Route
            path="/admin/reports"
            element={<AdminReports />}
          />

          <Route
            path="/admin/notifications"
            element={<AdminNotifications />}
          />

        </Route>

        {/* PUBLIC HOME PAGE */}
        <Route path="/" element={<Home />} />

        {/* LOGIN AND REGISTER */}
        <Route element={<AuthRedirect />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>

        {/* FORGOT PASSWORD */}
        <Route
          path="/forgot-password"
          element={<ForgotPassword />}
        />

        {/* STUDENT PORTAL */}
        <Route element={<StudentLayout />}>

          <Route
            path="/dashboard"
            element={<Dashboard />}
          />

          <Route
            path="/profile"
            element={<Profile />}
          />

          <Route
            path="/explore"
            element={<ExploreScholarships />}
          />

          <Route
            path="/recommended"
            element={<RecommendedScholarships />}
          />

          <Route
            path="/reminders"
            element={<Reminders />}
          />

          <Route
            path="/saved"
            element={<SavedScholarships />}
          />

          <Route
            path="/scholarship/:id"
            element={<ScholarshipDetails />}
          />

          <Route
            path="/eligibility"
            element={<EligibilityAnalysis />}
          />

          <Route
            path="/settings"
            element={<Settings />}
          />

        </Route>

        {/* 404 PAGE */}
        <Route
          path="*"
          element={<h1>Page Not Found</h1>}
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;
