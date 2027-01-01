
import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import api from "../api/axios";

function AuthRedirect() {
  const [status, setStatus] = useState("checking");
  const [user, setUser] = useState(null);

  const location = useLocation();

  useEffect(() => {
    let active = true;

    const verifyUser = async () => {
      const access =
        localStorage.getItem("access") ||
        sessionStorage.getItem("access");

      const refresh =
        localStorage.getItem("refresh") ||
        sessionStorage.getItem("refresh");

      if (!access && !refresh) {
        if (active) setStatus("logged-out");
        return;
      }

      try {
        const response = await api.get("auth/me/");

        if (!active) return;

        const userData = response.data.user || response.data;

        const storage = localStorage.getItem("refresh")
          ? localStorage
          : sessionStorage;

        storage.setItem("user", JSON.stringify(userData));

        setUser(userData);
        setStatus("logged-in");
      } catch {
        if (!active) return;

        setStatus("logged-out");
      }
    };

    verifyUser();

    return () => {
      active = false;
    };
  }, []);

  if (status === "checking") {
    return <p>Checking your login...</p>;
  }

  if (status === "logged-in") {
    const destination =
      user?.role?.toLowerCase() === "admin"
        ? "/admin/dashboard"
        : "/dashboard";

    return <Navigate to={destination} replace />;
  }

  return <Outlet />;
}

export default AuthRedirect;
