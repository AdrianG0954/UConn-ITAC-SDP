"use client";

import { useContext, useEffect, useState } from "react";
import { GlobalDataContext } from "@/data/globalData";
import ApiClient from "../../apiClient";

export default function AccountSettingsHome() {
  const {
    baseURL,
    defaultHeaders,
    userFirstName,
    userLastName,
    userEmail,
    setUserFirstName,
    setUserLastName,
    setUserEmail,
    logout,
  } = useContext(GlobalDataContext);
  const [profileForm, setProfileForm] = useState({
    firstName: "",
    lastName: "",
    email: "",
  });
  const [passwordForm, setPasswordForm] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });
  const [profileMessage, setProfileMessage] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [profileError, setProfileError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [loadingProfile, setLoadingProfile] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const getReadableApiMessage = (error, fallbackMessage) => {
    const message = error?.message || fallbackMessage;
    const prefix = "API Error ";

    if (!message.startsWith(prefix)) {
      return message;
    }

    const payload = message.slice(message.indexOf(":") + 2);

    try {
      const parsed = JSON.parse(payload);
      return parsed?.detail || fallbackMessage;
    } catch {
      return payload || fallbackMessage;
    }
  };

  useEffect(() => {
    setProfileForm({
      firstName: userFirstName || "",
      lastName: userLastName || "",
      email: userEmail || "",
    });
  }, [userEmail, userFirstName, userLastName]);

  useEffect(() => {
    let isMounted = true;

    const loadProfile = async () => {
      setLoadingProfile(true);
      setProfileError("");

      try {
        const api = new ApiClient({ baseUrl: baseURL, defaultHeaders });
        const data = await api.get("/user/me");
        if (!isMounted) {
          return;
        }

        const firstName = data?.first_name || "";
        const lastName = data?.last_name || "";
        const email = data?.email || "";

        setProfileForm({
          firstName,
          lastName,
          email,
        });
        setUserFirstName(firstName);
        setUserLastName(lastName);
        setUserEmail(email);
        localStorage.setItem("first_name", firstName);
        localStorage.setItem("last_name", lastName);
        localStorage.setItem("email", email);
      } catch (err) {
        if (isMounted) {
          setProfileError(err?.message || "Failed to load account settings.");
        }
      } finally {
        if (isMounted) {
          setLoadingProfile(false);
        }
      }
    };

    loadProfile();

    return () => {
      isMounted = false;
    };
  }, [
    baseURL,
    defaultHeaders,
    setUserEmail,
    setUserFirstName,
    setUserLastName,
  ]);

  const handleProfileChange = (field, value) => {
    setProfileForm((prev) => ({ ...prev, [field]: value }));
    setProfileMessage("");
    setProfileError("");
  };

  const handlePasswordChange = (field, value) => {
    setPasswordForm((prev) => ({ ...prev, [field]: value }));
    setPasswordMessage("");
    setPasswordError("");
  };

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setProfileMessage("");
    setProfileError("");

    if (
      !profileForm.firstName.trim() ||
      !profileForm.lastName.trim() ||
      !profileForm.email.trim()
    ) {
      setProfileError("Please complete all profile fields.");
      return;
    }

    setSavingProfile(true);

    try {
      const api = new ApiClient({ baseUrl: baseURL, defaultHeaders });
      await api.patch("/user/me", {
        first_name: profileForm.firstName.trim(),
        last_name: profileForm.lastName.trim(),
        email: profileForm.email.trim(),
      });

      const normalizedEmail = profileForm.email.trim().toLowerCase();
      const trimmedFirstName = profileForm.firstName.trim();
      const trimmedLastName = profileForm.lastName.trim();

      setProfileForm({
        firstName: trimmedFirstName,
        lastName: trimmedLastName,
        email: normalizedEmail,
      });
      setUserFirstName(trimmedFirstName);
      setUserLastName(trimmedLastName);
      setUserEmail(normalizedEmail);
      localStorage.setItem("first_name", trimmedFirstName);
      localStorage.setItem("last_name", trimmedLastName);
      localStorage.setItem("email", normalizedEmail);
      setProfileMessage("Profile updated successfully.");
    } catch (err) {
      setProfileError(getReadableApiMessage(err, "Failed to update profile."));
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setPasswordMessage("");
    setPasswordError("");

    if (
      !passwordForm.currentPassword ||
      !passwordForm.newPassword ||
      !passwordForm.confirmPassword
    ) {
      setPasswordError("Please complete all password fields.");
      return;
    }

    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setPasswordError("New password and confirmation do not match.");
      return;
    }

    setSavingPassword(true);

    try {
      const api = new ApiClient({ baseUrl: baseURL, defaultHeaders });
      await api.patch(
        "/user/me/password",
        {
          current_password: passwordForm.currentPassword,
          new_password: passwordForm.newPassword,
        },
        {},
        { suppressAuthExpired: true },
      );

      setPasswordForm({
        currentPassword: "",
        newPassword: "",
        confirmPassword: "",
      });
      setPasswordMessage(
        "Password updated successfully. Please sign in again.",
      );
      setTimeout(() => {
        logout();
      }, 1200);
    } catch (err) {
      setPasswordError(
        getReadableApiMessage(err, "Failed to update password."),
      );
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="h-full w-full overflow-y-auto bg-background p-8 text-black">
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-6">
        <div className="rounded-3xl border-2 border-darker_foregrund bg-foreground px-8 py-7">
          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-uconnBlue">
            Account
          </p>
          <h1 className="mt-2 text-3xl font-semibold">Account Settings</h1>
          <p className="mt-3 max-w-2xl text-sm text-black/70">
            Manage the profile details tied to your sign-in
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-[1.2fr_.8fr]">
          <form
            onSubmit={handleProfileSubmit}
            className="rounded-3xl border-2 border-darker_foregrund bg-foreground p-7"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-2xl font-semibold">Profile Information</h2>
                <p className="mt-2 text-sm text-black/70">
                  Update the personal details shown throughout the app.
                </p>
              </div>
            </div>

            {loadingProfile ? (
              <div className="mt-6 rounded-2xl border border-black/10 bg-white px-4 py-3 text-sm text-black/70">
                Loading current profile...
              </div>
            ) : null}

            <div className="mt-6 grid gap-4 md:grid-cols-2">
              <label className="flex flex-col gap-2 text-sm font-medium">
                First Name
                <input
                  type="text"
                  value={profileForm.firstName}
                  onChange={(e) =>
                    handleProfileChange("firstName", e.target.value)
                  }
                  disabled={loadingProfile || savingProfile}
                  className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
                />
              </label>

              <label className="flex flex-col gap-2 text-sm font-medium">
                Last Name
                <input
                  type="text"
                  value={profileForm.lastName}
                  onChange={(e) =>
                    handleProfileChange("lastName", e.target.value)
                  }
                  disabled={loadingProfile || savingProfile}
                  className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
                />
              </label>
            </div>

            <label className="mt-4 flex flex-col gap-2 text-sm font-medium">
              Email
              <input
                type="email"
                value={profileForm.email}
                onChange={(e) => handleProfileChange("email", e.target.value)}
                disabled={loadingProfile || savingProfile}
                className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
              />
            </label>

            {profileError ? (
              <p className="mt-4 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
                {profileError}
              </p>
            ) : null}

            {profileMessage ? (
              <p className="mt-4 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                {profileMessage}
              </p>
            ) : null}

            <div className="mt-6 flex justify-end">
              <button
                type="submit"
                disabled={loadingProfile || savingProfile}
                className="rounded-xl bg-uconnBlue px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90"
              >
                {savingProfile ? "Saving..." : "Save Profile Changes"}
              </button>
            </div>
          </form>

          <div className="rounded-3xl border-2 border-darker_foregrund bg-foreground p-7">
            <h2 className="text-2xl font-semibold">Password</h2>

            <form onSubmit={handlePasswordSubmit} className="mt-6">
              <div className="flex flex-col gap-4">
                <label className="flex flex-col gap-2 text-sm font-medium">
                  Current Password
                  <input
                    type="password"
                    value={passwordForm.currentPassword}
                    onChange={(e) =>
                      handlePasswordChange("currentPassword", e.target.value)
                    }
                    disabled={savingPassword}
                    className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
                  />
                </label>

                <label className="flex flex-col gap-2 text-sm font-medium">
                  New Password
                  <input
                    type="password"
                    value={passwordForm.newPassword}
                    onChange={(e) =>
                      handlePasswordChange("newPassword", e.target.value)
                    }
                    disabled={savingPassword}
                    className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
                  />
                </label>

                <label className="flex flex-col gap-2 text-sm font-medium">
                  Confirm New Password
                  <input
                    type="password"
                    value={passwordForm.confirmPassword}
                    onChange={(e) =>
                      handlePasswordChange("confirmPassword", e.target.value)
                    }
                    disabled={savingPassword}
                    className="rounded-xl border border-black/15 bg-white px-4 py-3 text-base outline-none transition focus:border-uconnBlue focus:ring-2 focus:ring-uconnBlue/20"
                  />
                </label>
              </div>

              {passwordError ? (
                <p className="mt-4 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
                  {passwordError}
                </p>
              ) : null}

              {passwordMessage ? (
                <p className="mt-4 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                  {passwordMessage}
                </p>
              ) : null}

              <div className="mt-6 flex justify-end">
                <button
                  type="submit"
                  disabled={savingPassword}
                  className="rounded-xl border border-darker_foregrund bg-white px-5 py-3 text-sm font-semibold text-black transition hover:bg-black/5"
                >
                  {savingPassword ? "Updating..." : "Update Password"}
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
