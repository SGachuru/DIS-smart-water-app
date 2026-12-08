import React from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";
import CustomerPortal from "./CustomerPortal.jsx";
import "./styles.css";

const path = window.location.pathname;
if (path === "/") window.history.replaceState(null, "", "/admin");

const page = path === "/portal"
  ? <CustomerPortal />
  : path === "/admin" || path === "/"
    ? <App />
    : <main className="portal-loading">Page not found.</main>;

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    {page}
  </React.StrictMode>,
);
