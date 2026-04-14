"use client";

import { useContext, useEffect, useState } from "react";
import { GlobalDataContext } from "@/data/globalData";

export default function AdminViewHome() {
  const { isAdmin, baseURL, defaultHeaders, setMainContentPage } =
    useContext(GlobalDataContext);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [activeUserId, setActiveUserId] = useState(null);
  const [activeAction, setActiveAction] = useState("");
  const [userToPromote, setUserToPromote] = useState(null);
  const [userToResetPassword, setUserToResetPassword] = useState(null);
  const [temporaryPassword, setTemporaryPassword] = useState("");
  const [userToDelete, setUserToDelete] = useState(null);
  const [fetchParams, setFetchParams] = useState({
    is_active: "",
    role: "",
    reset_password: "",
    sort_by: "",
    sort_direction: "",
  });
  const [ocrEnabled, setOcrEnabled] = useState(null);
  const [ocrLoading, setOcrLoading] = useState(true);
  const [ocrSaving, setOcrSaving] = useState(false);
  const [ocrError, setOcrError] = useState("");

  useEffect(() => {
    if (!isAdmin) {
      setOcrLoading(false);
      setOcrEnabled(null);
      return;
    }

    let isMounted = true;

    const dispatchAuthExpired = async (response) => {
      if (response.status !== 401 || typeof window === "undefined") {
        return false;
      }
      const text = await response.text();
      window.dispatchEvent(
        new CustomEvent("auth-expired", {
          detail: {
            status: response.status,
            message: text,
          },
        }),
      );
      return true;
    };

    const loadOcrStatus = async () => {
      setOcrLoading(true);
      setOcrError("");
      try {
        const response = await fetch(`${baseURL}/admin/ocr/status`, {
          headers: defaultHeaders,
        });
        if (!response.ok) {
          if (await dispatchAuthExpired(response)) {
            return;
          }
          let message = "Failed to load OCR setting.";
          try {
            const errJson = await response.json();
            message = errJson?.detail || message;
          } catch {
            const errText = await response.text();
            message = errText || message;
          }
          throw new Error(message);
        }
        const data = await response.json();
        if (isMounted) {
          setOcrEnabled(Boolean(data?.ocr_enabled));
        }
      } catch (err) {
        if (isMounted) {
          setOcrError(err?.message || "Failed to load OCR setting.");
          setOcrEnabled(null);
        }
      } finally {
        if (isMounted) {
          setOcrLoading(false);
        }
      }
    };

    loadOcrStatus();

    return () => {
      isMounted = false;
    };
  }, [baseURL, defaultHeaders, isAdmin]);

  useEffect(() => {
    // Admin boolean is set in globalData.js, and upon that, the Admin panel will be hidden
    // from them, but just in case, we we check isAdmin and return
    if (!isAdmin) return;

    let isMounted = true;

    const fetchUsers = async () => {
      setLoading(true);
      setError("");

      try {
        const query = new URLSearchParams();
        if (fetchParams.is_active) {
          query.append("is_active", fetchParams.is_active);
        }
        if (fetchParams.role) {
          query.append("role", fetchParams.role);
        }
        if (fetchParams.reset_password) {
          query.append("reset_password", fetchParams.reset_password);
        }
        if (fetchParams.sort_by && fetchParams.sort_direction) {
          query.append("sort_by", fetchParams.sort_by);
          query.append("sort_direction", fetchParams.sort_direction);
        }

        const response = await fetch(
          `${baseURL}/admin/users${query.toString() ? `?${query.toString()}` : ""}`,
          {
            headers: defaultHeaders,
          },
        );

        if (!response.ok) {
          if (await handleUnauthorized(response)) {
            return;
          }
          let message = "Failed to load users.";
          try {
            const errJson = await response.json();
            message = errJson?.detail || message;
          } catch {
            const errText = await response.text();
            message = errText || message;
          }
          throw new Error(message);
        }

        const data = await response.json();

        if (isMounted) {
          setUsers(Array.isArray(data) ? data : []);
        }
      } catch (err) {
        if (isMounted) {
          setError(err?.message || "Failed to load admin users.");
          setUsers([]);
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchUsers();

    return () => {
      isMounted = false;
    };
  }, [baseURL, defaultHeaders, fetchParams, isAdmin, setMainContentPage]);

  const updateFetchParam = (key, value) => {
    setFetchParams((prev) => {
      const next = {
        ...prev,
        [key]: value,
      };

      if (key === "sort_by" && !value) {
        next.sort_direction = "";
      }

      return next;
    });
  };

  const handleSortClick = (column) => {
    setFetchParams((prev) => {
      if (prev.sort_by !== column) {
        return {
          ...prev,
          sort_by: column,
          sort_direction: "ASC",
        };
      }

      if (prev.sort_direction === "ASC") {
        return {
          ...prev,
          sort_direction: "DESC",
        };
      }

      return {
        ...prev,
        sort_by: "",
        sort_direction: "",
      };
    });
  };

  const getSortLabel = (column) => {
    if (fetchParams.sort_by !== column) {
      return "";
    }

    return fetchParams.sort_direction === "ASC" ? "↑" : "↓";
  };

  const headerCellClass = (active) =>
    active
      ? "rounded-xl bg-slate-200/80 text-slate-900 shadow-sm"
      : "rounded-xl";

  const headerSelectClass = (active) =>
    `rounded-lg border px-2 py-2 text-xs font-medium ${
      active
        ? "border-slate-500 bg-slate-100 text-slate-900"
        : "border-black/15 bg-white text-black"
    }`;

  const updateUserRow = (userId, updates) => {
    setUsers((prev) =>
      prev.map((user) => (user.id === userId ? { ...user, ...updates } : user)),
    );
  };

  const removeUserRow = (userId) => {
    setUsers((prev) => prev.filter((user) => user.id !== userId));
  };

  const handleUnauthorized = async (response) => {
    if (response.status !== 401 || typeof window === "undefined") {
      return false;
    }

    const text = await response.text();
    window.dispatchEvent(
      new CustomEvent("auth-expired", {
        detail: {
          status: response.status,
          message: text,
        },
      }),
    );
    return true;
  };

  const setGlobalOcr = async (enable) => {
    setOcrSaving(true);
    setOcrError("");
    try {
      const params = new URLSearchParams({ enable: String(enable) });
      const response = await fetch(
        `${baseURL}/admin/ocr/configure?${params.toString()}`,
        {
          method: "POST",
          headers: defaultHeaders,
        },
      );

      if (!response.ok) {
        if (await handleUnauthorized(response)) {
          return;
        }
        let message = "Failed to update OCR setting.";
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      const data = await response.json();
      setOcrEnabled(Boolean(data?.ocr_enabled));
    } catch (err) {
      setOcrError(err?.message || "Failed to update OCR setting.");
    } finally {
      setOcrSaving(false);
    }
  };

  const handleVerifyUser = async (userId) => {
    setActiveUserId(userId);
    setActiveAction("verify");
    setActionError("");

    try {
      const response = await fetch(`${baseURL}/admin/user/${userId}/verify`, {
        method: "PATCH",
        headers: defaultHeaders,
      });

      if (!response.ok) {
        if (await handleUnauthorized(response)) {
          return;
        }
        let message = "Failed to verify user.";
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      updateUserRow(userId, { is_active: true });
    } catch (err) {
      setActionError(err?.message || "Failed to verify user.");
    } finally {
      setActiveUserId(null);
      setActiveAction("");
    }
  };

  const handleMakeAdmin = async () => {
    if (!userToPromote) {
      return;
    }

    setActiveUserId(userToPromote.id);
    setActiveAction("role");
    setActionError("");

    try {
      const response = await fetch(
        `${baseURL}/admin/user/${userToPromote.id}/role`,
        {
          method: "PATCH",
          headers: defaultHeaders,
        },
      );

      if (!response.ok) {
        if (await handleUnauthorized(response)) {
          return;
        }
        let message = "Failed to update role.";
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      updateUserRow(userToPromote.id, { role: "admin" });
      setUserToPromote(null);
    } catch (err) {
      setActionError(err?.message || "Failed to update role.");
    } finally {
      setActiveUserId(null);
      setActiveAction("");
    }
  };

  const handleDeleteUser = async () => {
    if (!userToDelete) {
      return;
    }

    setActiveUserId(userToDelete.id);
    setActiveAction("delete");
    setActionError("");

    try {
      const response = await fetch(`${baseURL}/admin/user/${userToDelete.id}`, {
        method: "DELETE",
        headers: defaultHeaders,
      });

      if (!response.ok) {
        if (await handleUnauthorized(response)) {
          return;
        }
        let message = "Failed to delete user.";
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      removeUserRow(userToDelete.id);
      setUserToDelete(null);
    } catch (err) {
      setActionError(err?.message || "Failed to delete user.");
    } finally {
      setActiveUserId(null);
      setActiveAction("");
    }
  };

  const handleGenerateTempPassword = async () => {
    if (!userToResetPassword) {
      return;
    }

    setActiveUserId(userToResetPassword.id);
    setActiveAction("reset_password");
    setActionError("");

    try {
      const response = await fetch(
        `${baseURL}/admin/user/${userToResetPassword.id}/reset_password`,
        {
          method: "POST",
          headers: defaultHeaders,
        },
      );

      if (!response.ok) {
        if (await handleUnauthorized(response)) {
          return;
        }
        let message = "Failed to generate temporary password.";
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      const data = await response.json();
      setTemporaryPassword(data?.temporary_password || "");
      updateUserRow(userToResetPassword.id, { reset_password: false });
    } catch (err) {
      setActionError(err?.message || "Failed to generate temporary password.");
    } finally {
      setActiveUserId(null);
      setActiveAction("");
    }
  };

  const statusBadgeClass = (active) =>
    active
      ? "bg-green-100 text-green-700 border-green-200"
      : "bg-amber-100 text-amber-700 border-amber-200";

  const roleBadgeClass = (role) =>
    role === "admin"
      ? "bg-rose-50 text-rose-700 border-rose-200"
      : "bg-slate-100 text-slate-700 border-slate-200";

  const resetRequestBadgeClass = (hasRequest) =>
    hasRequest
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : "bg-slate-100 text-slate-600 border-slate-200";

  return (
    <div className="h-full w-full bg-background p-8 text-black overflow-y-auto">
      {userToPromote ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <div className="w-full max-w-md rounded-2xl border-2 border-darker_foregrund bg-white p-6 shadow-xl">
            <h2 className="text-xl font-semibold">Promote User?</h2>
            <p className="mt-3 text-sm text-black/70">
              This will give{" "}
              <span className="font-semibold text-black">
                {userToPromote.first_name} {userToPromote.last_name}
              </span>{" "}
              admin access.
            </p>

            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setUserToPromote(null)}
                disabled={activeAction === "role"}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                onClick={handleMakeAdmin}
                disabled={activeAction === "role"}
                className="rounded-lg border border-slate-400 px-4 py-2 text-sm font-medium text-slate-800 transition-colors hover:bg-slate-100 hover:border-slate-600 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
              >
                {activeAction === "role" ? "Updating..." : "Make Admin"}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {userToResetPassword ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <div className="w-full max-w-md rounded-2xl border-2 border-darker_foregrund bg-white p-6 shadow-xl">
            <h2 className="text-xl font-semibold">
              Generate Temporary Password?
            </h2>
            <p className="mt-3 text-sm text-black/70">
              Generate a temporary password for{" "}
              <span className="font-semibold text-black">
                {userToResetPassword.first_name} {userToResetPassword.last_name}
              </span>
              .
            </p>

            {temporaryPassword ? (
              <div className="mt-4 rounded-xl border border-green-200 bg-green-50 p-4">
                <p className="text-sm font-medium text-green-800">
                  Temporary password
                </p>
                <p className="mt-2 break-all font-mono text-sm text-green-900">
                  {temporaryPassword}
                </p>
              </div>
            ) : null}

            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => {
                  setUserToResetPassword(null);
                  setTemporaryPassword("");
                }}
                disabled={activeAction === "reset_password"}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {temporaryPassword ? "Close" : "Cancel"}
              </button>
              {!temporaryPassword ? (
                <button
                  onClick={handleGenerateTempPassword}
                  disabled={activeAction === "reset_password"}
                  className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-emerald-700 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {activeAction === "reset_password"
                    ? "Generating..."
                    : "Generate Password"}
                </button>
              ) : null}
            </div>
          </div>
        </div>
      ) : null}

      {userToDelete ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <div className="w-full max-w-md rounded-2xl border-2 border-darker_foregrund bg-white p-6 shadow-xl">
            <h2 className="text-xl font-semibold">Delete User?</h2>
            <p className="mt-3 text-sm text-black/70">
              This will permanently remove{" "}
              <span className="font-semibold text-black">
                {userToDelete.first_name} {userToDelete.last_name}
              </span>
              .
            </p>

            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setUserToDelete(null)}
                disabled={activeAction === "delete"}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteUser}
                disabled={activeAction === "delete"}
                className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-red-700 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
              >
                {activeAction === "delete" ? "Deleting..." : "Delete User"}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <div className="mb-6">
        <h1 className="text-3xl font-semibold">Admin View</h1>
        <p className="text-sm text-black/70">
          User accounts requiring admin attention and global parsing options.
        </p>
      </div>

      {isAdmin ? (
        <div className="mb-6 rounded-2xl border-2 border-darker_foregrund bg-foreground p-6">
          <h2 className="text-lg font-semibold">Global PDF text (OCR)</h2>
          <p className="mt-1 max-w-3xl text-sm text-black/70">
            When PaddleOCR is on, the server can read text from scanned or image
            pages. When off, only embedded PDF text is used for everyone on this
            API instance. Classify and parse jobs both respect this setting.
          </p>
          {ocrError ? (
            <div className="mt-3 rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">
              {ocrError}
            </div>
          ) : null}
          <div className="mt-4 flex flex-wrap items-center gap-4">
            {ocrLoading ? (
              <span className="text-sm text-black/60">Loading setting…</span>
            ) : ocrEnabled === null ? (
              <span className="text-sm text-black/60">
                OCR setting is unavailable. Refresh the page to try again.
              </span>
            ) : (
              <label className="inline-flex cursor-pointer select-none items-center gap-3">
                <span className="text-sm font-medium text-black">
                  PaddleOCR enabled
                </span>
                <input
                  type="checkbox"
                  className="h-5 w-5 cursor-pointer rounded border-slate-300 text-blue-600 focus:ring-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
                  checked={ocrEnabled}
                  disabled={ocrSaving}
                  onChange={(e) => setGlobalOcr(e.target.checked)}
                />
                <span className="text-sm text-black/70">
                  {ocrEnabled ? "On" : "Off"}
                </span>
              </label>
            )}
            {ocrSaving ? (
              <span className="text-sm text-black/60">Saving…</span>
            ) : null}
          </div>
        </div>
      ) : null}

      {actionError ? (
        <div className="mb-4 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {actionError}
        </div>
      ) : null}

      {error ? (
        <div className="rounded-2xl border-2 border-red-300 bg-red-50 p-6 text-red-700">
          {error}
        </div>
      ) : (
        <div className="rounded-2xl border-2 border-darker_foregrund bg-foreground overflow-hidden">
          <div className="flex items-center justify-end border-b border-black/10 px-6 py-3">
            <button
              type="button"
              onClick={() =>
                setFetchParams({
                  is_active: "",
                  role: "",
                  reset_password: "",
                  sort_by: "",
                  sort_direction: "",
                })
              }
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100"
            >
              Clear Filters
            </button>
          </div>

          <div className="grid grid-cols-[1.3fr_1.3fr_.95fr_.95fr_1.2fr_2.15fr] gap-4 border-b-2 border-darker_foregrund px-6 py-4 font-semibold">
            <div className="min-w-0">
              <button
                type="button"
                onClick={() => handleSortClick("first_name")}
                className={`flex w-full items-center justify-start gap-2 px-3 py-2 text-left transition-colors hover:text-slate-700 ${headerCellClass(fetchParams.sort_by === "first_name")}`}
              >
                <span>First Name</span>
                <span className="text-sm text-black/50">
                  {getSortLabel("first_name")}
                </span>
              </button>
            </div>
            <div className="min-w-0">
              <button
                type="button"
                onClick={() => handleSortClick("last_name")}
                className={`flex w-full items-center justify-start gap-2 px-3 py-2 text-left transition-colors hover:text-slate-700 ${headerCellClass(fetchParams.sort_by === "last_name")}`}
              >
                <span>Last Name</span>
                <span className="text-sm text-black/50">
                  {getSortLabel("last_name")}
                </span>
              </button>
            </div>
            <div className="min-w-0">
              <label
                className={`flex w-full flex-col gap-2 px-3 py-2 text-sm font-semibold ${headerCellClass(fetchParams.is_active !== "")}`}
              >
                <span>Status</span>
                <select
                  value={fetchParams.is_active}
                  onChange={(e) =>
                    updateFetchParam("is_active", e.target.value)
                  }
                  className={headerSelectClass(fetchParams.is_active !== "")}
                >
                  <option value="">All</option>
                  <option value="true">Verified</option>
                  <option value="false">Pending</option>
                </select>
              </label>
            </div>
            <div className="min-w-0">
              <label
                className={`flex w-full flex-col gap-2 px-3 py-2 text-sm font-semibold ${headerCellClass(fetchParams.role !== "")}`}
              >
                <span>Role</span>
                <select
                  value={fetchParams.role}
                  onChange={(e) => updateFetchParam("role", e.target.value)}
                  className={headerSelectClass(fetchParams.role !== "")}
                >
                  <option value="">All</option>
                  <option value="user">User</option>
                  <option value="admin">Admin</option>
                </select>
              </label>
            </div>
            <div className="min-w-0">
              <label
                className={`flex w-full flex-col gap-2 px-3 py-2 text-sm font-semibold ${headerCellClass(fetchParams.reset_password !== "")}`}
              >
                <span>Password Reset Request</span>
                <select
                  value={fetchParams.reset_password}
                  onChange={(e) =>
                    updateFetchParam("reset_password", e.target.value)
                  }
                  className={headerSelectClass(
                    fetchParams.reset_password !== "",
                  )}
                >
                  <option value="">All</option>
                  <option value="true">Requested</option>
                  <option value="false">Not Requested</option>
                </select>
              </label>
            </div>
            <div className="px-3 py-2">Actions</div>
          </div>

          {loading ? (
            <div className="p-6">Loading users...</div>
          ) : users.length === 0 ? (
            <div className="p-6 text-black/70">No users found.</div>
          ) : (
            users.map((user) => (
              <div
                key={user.id}
                className="grid grid-cols-[1.3fr_1.3fr_.95fr_.95fr_1.2fr_2.15fr] gap-4 px-6 py-4 border-b border-black/10 last:border-b-0 items-center"
              >
                <div>{user.first_name}</div>
                <div>{user.last_name}</div>
                <div>
                  <span
                    className={`inline-flex rounded-full border px-3 py-1 text-xs font-medium ${statusBadgeClass(user.is_active)}`}
                  >
                    {user.is_active ? "Verified" : "Pending"}
                  </span>
                </div>
                <div>
                  <span
                    className={`inline-flex rounded-full border px-3 py-1 text-xs font-medium uppercase ${roleBadgeClass(user.role)}`}
                  >
                    {user.role}
                  </span>
                </div>
                <div>
                  <span
                    className={`inline-flex rounded-full border px-3 py-1 text-xs font-medium ${resetRequestBadgeClass(user.reset_password)}`}
                  >
                    {user.reset_password ? "Requested" : "Not Requested"}
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {!user.is_active ? (
                    <button
                      onClick={() => handleVerifyUser(user.id)}
                      disabled={activeUserId === user.id}
                      className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white cursor-pointer transition-colors hover:bg-blue-700 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {activeUserId === user.id && activeAction === "verify"
                        ? "Verifying..."
                        : "Verify"}
                    </button>
                  ) : null}

                  {user.role !== "admin" ? (
                    <button
                      onClick={() => setUserToPromote(user)}
                      disabled={activeUserId === user.id}
                      className="rounded-lg border border-slate-400 px-3 py-2 text-sm font-medium text-slate-800 cursor-pointer transition-colors hover:bg-slate-100 hover:border-slate-600 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {activeUserId === user.id && activeAction === "role"
                        ? "Updating..."
                        : "Make Admin"}
                    </button>
                  ) : null}

                  {user.reset_password ? (
                    <button
                      onClick={() => {
                        setUserToResetPassword(user);
                        setTemporaryPassword("");
                      }}
                      disabled={activeUserId === user.id}
                      className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white cursor-pointer transition-colors hover:bg-emerald-700 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {activeUserId === user.id &&
                      activeAction === "reset_password"
                        ? "Generating..."
                        : "Generate Temp Password"}
                    </button>
                  ) : null}

                  <button
                    onClick={() => setUserToDelete(user)}
                    disabled={activeUserId === user.id}
                    className="rounded-lg border border-red-300 px-3 py-2 text-sm font-medium text-red-700 cursor-pointer transition-colors hover:bg-red-50 hover:border-red-500 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
