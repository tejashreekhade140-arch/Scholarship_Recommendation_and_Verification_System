
import api from "./axios";

// Login user
export const loginUser = async (email, password, rememberMe) => {
  const response = await api.post("auth/login/", {
    email,
    password,
  });

  const data = response.data;

  // Validate the response before saving tokens.
  if (
    !data?.user ||
    !data?.tokens?.access ||
    !data?.tokens?.refresh
  ) {
    throw new Error("Invalid login response received from the server.");
  }

  // Clear previously stored tokens.
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  sessionStorage.removeItem("access");
  sessionStorage.removeItem("refresh");

  // Save tokens according to Remember me.
  const storage = rememberMe ? localStorage : sessionStorage;

  storage.setItem("access", data.tokens.access);
  storage.setItem("refresh", data.tokens.refresh);

  return data;
};
