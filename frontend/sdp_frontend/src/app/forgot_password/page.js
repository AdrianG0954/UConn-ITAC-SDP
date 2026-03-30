"use client";

import { useContext, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { GlobalDataContext } from "@/data/globalData";

export default function ForgotPasswordPage() {
  const { baseURL } = useContext(GlobalDataContext);

  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const handleForgotPassword = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (!email) {
      setError("Please enter your email.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${baseURL}/user/forgot_password`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });

      if (response.status >= 500) {
        setError("Something went wrong. Please try again.");
        return;
      }

      setSuccess(true);
      setEmail("");
    } catch (err) {
      console.error("Forgot password request failed:", err);
      setError("Unable to submit the request right now. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-foreground text-text_color px-4">
      <form
        onSubmit={handleForgotPassword}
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
            Forgot password
          </h1>
        </div>

        <p className="mb-4 w-full text-sm text-black/70">
          Enter the email tied to your account and we&apos;ll submit a reset request.
        </p>

        <div className="w-full">
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="mt-6 w-full rounded-lg bg-blue-600 py-3 text-white font-medium transition hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Submitting..." : "Submit request"}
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
            If this email exists, password reset instructions have been sent.
          </p>
        ) : null}
      </form>
    </div>
  );
}
