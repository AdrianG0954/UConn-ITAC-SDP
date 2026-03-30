"use client";

import { useContext, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { GlobalDataContext } from "@/data/globalData";

export default function ResetPasswordPage() {
  const router = useRouter();
  const {
    baseURL,
    defaultHeaders,
    logout,
  } = useContext(GlobalDataContext);

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const handleResetPassword = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (!newPassword || !confirmPassword) {
      setError("Please fill out both password fields.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${baseURL}/user/reset_password`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          ...defaultHeaders,
        },
        body: JSON.stringify({
          new_password: newPassword,
        }),
      });

      if (!response.ok) {
        let message = `Password reset failed (${response.status})`;
        try {
          const errJson = await response.json();
          message = errJson?.detail || message;
        } catch {
          const errText = await response.text();
          message = errText || message;
        }
        throw new Error(message);
      }

      setSuccess(true);
      setNewPassword("");
      setConfirmPassword("");

      logout();
      router.push("/");
    } catch (err) {
      console.error("Password reset failed:", err);
      setError(err?.message || "Failed to reset password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-foreground text-text_color px-4">
      <form
        onSubmit={handleResetPassword}
        className="w-full max-w-md bg-background p-8 rounded-xl shadow-lg flex flex-col items-center justify-center"
      >
        <div className="relative flex items-center mb-6 w-full">
          <div className="cursor-pointer">
            <Image
              src="/ITAC_LOGO.png"
              alt="Itac Logo"
              width={100}
              height={0}
            />
          </div>

          <h1 className="absolute left-1/2 -translate-x-1/2 text-2xl font-semibold">
            Reset password
          </h1>
        </div>

        <p className="mb-4 w-full text-sm text-black/70">
          Enter a new password to finish signing in.
        </p>

        <div className="space-y-4 w-full">
          <input
            type="password"
            placeholder="New password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />

          <input
            type="password"
            placeholder="Confirm new password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="mt-6 w-full rounded-lg bg-blue-600 py-3 text-white font-medium transition hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Updating..." : "Update password"}
        </button>

        <div className="mt-4 text-sm text-center text-text_color">
          <Link href="/" className="text-blue-600 hover:underline font-medium">
            Back to sign in
          </Link>
        </div>

        {error ? (
          <p className="mt-4 text-sm text-center text-red-600">
            {error}
          </p>
        ) : null}

        {success ? (
          <p className="mt-4 text-sm text-center text-green-600">
            Password updated successfully.
          </p>
        ) : null}
      </form>
    </div>
  );
}
