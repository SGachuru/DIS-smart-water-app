import React from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";
import CustomerPortal from "./CustomerPortal.jsx";
import Landing from "./Landing.jsx";
import "./styles.css";

const path = window.location.pathname;

const page = path === "/portal"
  ? <CustomerPortal />
  : path === "/"
    ? <Landing />
    : path === "/admin"
    ? <App />
    : <main className="portal-loading">Page not found.</main>;

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    {page}
  </React.StrictMode>,
);
