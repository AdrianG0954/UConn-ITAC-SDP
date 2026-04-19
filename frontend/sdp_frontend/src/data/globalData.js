"use client";

import { createContext, useEffect, useState } from "react";
import { MAIN_CONTENT_PAGE } from "./mainContentPages";

/**
 * Global UI shell: auth/session, API base URL, default fetch headers, upload limits,
 * and which main-area view is shown (`MainContentPage`).
 *
 * Effect order / responsibilities:
 * 1. **Mount hydrate** — Read `localStorage` (token, name, email), set `isAuthenticated`
 *    and `Authorization` header, then `authReady`.
 * 2. **`auth-expired` listener** — `ApiClient` dispatches on 401; we clear session via `logout`.
 * 3. **Token validation** — If a real bearer token exists, GET `/user/me`; 401 ⇒ `logout`.
 *    Network errors are ignored so transient failures do not sign the user out.
 * 4. **Admin probe** — If authenticated, GET `/admin/users`: 200 ⇒ `isAdmin`, 403 ⇒ not admin,
 *    401 ⇒ `logout`. Runs after auth header is stable.
 */
export const GlobalDataContext = createContext();

const MAX_UPLOAD_LIMIT = 50;
const MAX_PDF_SIZE = 1024 * 1024 * 100;

export default function GlobalDataProvider({ children }) {
  const [MainContentPage, setMainContentPage] = useState(
    MAIN_CONTENT_PAGE.BILL_UPLOAD,
  );
  console.log("Using API base URL:", process.env.NEXT_PUBLIC_DOMAIN_NAME_URL);
  const baseURL = process.env.NEXT_PUBLIC_DOMAIN_NAME_URL || "http://127.0.0.1:80";
  const [userFirstName, setUserFirstName] = useState("");
  const [userLastName, setUserLastName] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [defaultHeaders, setDefaultHeaders] = useState({
    Authorization: "Bearer token_here",
  });

  const logout = () => {
    try {
      localStorage.removeItem("access_token");
      localStorage.removeItem("first_name");
      localStorage.removeItem("last_name");
      localStorage.removeItem("email");
    } catch {
      // ignore storage issues
    }

    setUserFirstName("");
    setUserLastName("");
    setUserEmail("");
    setIsAuthenticated(false);
    setIsAdmin(false);
    setAuthReady(true);
    setDefaultHeaders({ Authorization: "Bearer token_here" });
    setMainContentPage(MAIN_CONTENT_PAGE.BILL_UPLOAD);
  };

  // (1) Hydrate session from localStorage on first paint.
  useEffect(() => {
    try {
      const token = localStorage.getItem("access_token");
      const firstName = localStorage.getItem("first_name") || "";
      const lastName = localStorage.getItem("last_name") || "";
      const email = localStorage.getItem("email") || "";

      setUserFirstName(firstName);
      setUserLastName(lastName);
      setUserEmail(email);
      setIsAuthenticated(Boolean(token));
      setDefaultHeaders({
        Authorization: token ? `Bearer ${token}` : "Bearer token_here",
      });
    } catch {
      setUserFirstName("");
      setUserLastName("");
      setUserEmail("");
      setIsAuthenticated(false);
      setIsAdmin(false);
      setDefaultHeaders({ Authorization: "Bearer token_here" });
    } finally {
      setAuthReady(true);
    }
  }, []);

  // (2) API 401 handling from ApiClient → logout.
  useEffect(() => {
    const handleAuthExpired = () => {
      logout();
    };

    window.addEventListener("auth-expired", handleAuthExpired);
    return () => {
      window.removeEventListener("auth-expired", handleAuthExpired);
    };
  }, []);

  // (3) Validate stored token against backend (401 ⇒ logout).
  useEffect(() => {
    const authHeader = defaultHeaders.Authorization;

    if (!isAuthenticated || !authHeader || authHeader === "Bearer token_here") {
      return;
    }

    let isMounted = true;

    const validateStoredToken = async () => {
      try {
        const response = await fetch(`${baseURL}/user/me`, {
          headers: {
            Authorization: authHeader,
          },
        });

        if (!isMounted) return;

        if (response.status === 401) {
          logout();
        }
      } catch {
        // Leave the current session state alone on transient network failures.
      }
    };

    validateStoredToken();

    return () => {
      isMounted = false;
    };
  }, [baseURL, defaultHeaders.Authorization, isAuthenticated]);

  // (4) Derive admin flag from `/admin/users` (401 ⇒ logout, 403 ⇒ not admin).
  useEffect(() => {
    const authHeader = defaultHeaders.Authorization;

    if (!isAuthenticated || !authHeader || authHeader === "Bearer token_here") {
      setIsAdmin(false);
      return;
    }

    let isMounted = true;

    const checkAdminAccess = async () => {
      try {
        const response = await fetch(`${baseURL}/admin/users`, {
          headers: {
            Authorization: authHeader,
          },
        });

        if (!isMounted) return;

        if (response.ok) {
          setIsAdmin(true);
          return;
        }

        if (response.status === 403) {
          setIsAdmin(false);
          return;
        }

        if (response.status === 401) {
          logout();
          return;
        }

        setIsAdmin(false);
      } catch {
        if (isMounted) {
          setIsAdmin(false);
        }
      }
    };

    checkAdminAccess();

    return () => {
      isMounted = false;
    };
  }, [baseURL, defaultHeaders.Authorization, isAuthenticated]);

  return (
    <GlobalDataContext.Provider
      value={{
        MainContentPage,
        setMainContentPage,
        baseURL,
        defaultHeaders,
        maxUploadLimit: MAX_UPLOAD_LIMIT,
        maxPdfSize: MAX_PDF_SIZE,
        setDefaultHeaders,
        userFirstName,
        setUserFirstName,
        userLastName,
        setUserLastName,
        userEmail,
        setUserEmail,
        isAuthenticated,
        setIsAuthenticated,
        authReady,
        isAdmin,
        setIsAdmin,
        logout,
      }}
    >
      {children}
    </GlobalDataContext.Provider>
  );
}
