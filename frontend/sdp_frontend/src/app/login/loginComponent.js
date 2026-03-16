"use client";

import { useState } from "react";
import Image from "next/image";

export default function LoginPage({setLoginSuccess}) {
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


          setSuccess(true);
          setLoginSuccess(true);
          const data = await response.json();

          console.log("Token:", data);

          // Save token (optional)
          localStorage.setItem("access_token", data.access_token);
          setLoading(false);

          return data.access_token;
          







      } catch (error) {
        console.error("Login failed:", error);
        return null;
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

        {error && (
          <p className="mt-4 text-sm text-center text-red-600">
            {error}
          </p>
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
