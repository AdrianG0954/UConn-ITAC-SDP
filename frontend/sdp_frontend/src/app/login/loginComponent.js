"use client";

import { useContext, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { GlobalDataContext } from "@/data/globalData";
import { MAIN_CONTENT_PAGE } from "@/data/mainContentPages";

export default function LoginPage() {
  const router = useRouter();
  const {
    baseURL,
    setDefaultHeaders,
    setIsAuthenticated,
    setUserFirstName,
    setUserLastName,
    setUserEmail,
  } = useContext(GlobalDataContext);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (!email || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${baseURL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        let message = `Login failed (${response.status})`;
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

      const token = data?.access_token;
      const tokenType = data?.token_type || "bearer";

      if (!token) {
        throw new Error("Login succeeded but no access token returned.");
      }

      const userResponse = await fetch(`${baseURL}/user/me`, {
        headers: { Authorization: `${tokenType} ${token}` },
      });
      if (!userResponse.ok) {
        throw new Error("Failed to get user data.");
      }
      const userData = await userResponse.json();
      const firstName = userData?.first_name;
      const lastName = userData?.last_name;
      const localMustResetPassword =
        userData?.must_reset_password || userData?.must_change_password;

      localStorage.setItem("access_token", token);
      localStorage.setItem("first_name", firstName);
      localStorage.setItem("last_name", lastName);
      localStorage.setItem("email", email.trim().toLowerCase());
      setDefaultHeaders({ Authorization: `${tokenType} ${token}` });

      if (localMustResetPassword) {
        setLoading(false);
        router.replace("/reset_password");
        return;
      }

      setSuccess(true);
      setUserFirstName(firstName);
      setUserLastName(lastName);
      setUserEmail(email.trim().toLowerCase());
      setIsAuthenticated(true);
      setLoading(false);
    } catch (error) {
      console.error("Login failed:", error);
      setError(error?.message || "Login failed.");
      setLoading(false);
    }
  };

  return (
    <div className="w-full flex items-center justify-center bg-foreground text-text_color ">
      <form
        onSubmit={handleLogin}
        className="w-full max-w-md bg-background p-8 rounded-xl shadow-lg flex flex-col items-center justify-center"
      >
        <div className="relative flex items-center mb-6 w-full">
          {/* Logo – left */}
          <div className=" cursor-pointer">
            <Image
              src="/ITAC_LOGO.png"
              alt="Itac Logo"
              width={100}
              height={0}
            />
          </div>

          {/* Centered title */}
          <h1 className="absolute left-1/2 -translate-x-1/2 text-2xl font-semibold">
            Sign in
          </h1>
        </div>
        <div className="space-y-4">
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />

          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="mt-6 w-full rounded-lg bg-blue-600 py-3 text-white font-medium hover:bg-blue-700 transition disabled:opacity-60"
        >
          {loading ? "Signing in..." : "Sign in"}
        </button>

        <div className="mt-4 text-sm text-center text-text_color">
          Need an account?{" "}
          <Link
            href="/create_account"
            className="text-blue-600 hover:underline font-medium"
          >
            Create account
          </Link>
        </div>

        <div className="mt-2 text-sm text-center">
          <Link
            href="/forgot_password"
            className="text-blue-600 hover:underline font-medium"
          >
            Forgot password?
          </Link>
        </div>

        {error && (
          <p className="mt-4 text-sm text-center text-red-600">{error}</p>
        )}

        {success && (
          <p className="mt-4 text-sm text-center text-green-600">
            Login successful ✅
          </p>
        )}
      </form>
    </div>
  );
}
