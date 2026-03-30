"use client";

import { useContext, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { GlobalDataContext } from "@/data/globalData";

export default function CreateAccountPage() {
  const router = useRouter();
  const { baseURL } = useContext(GlobalDataContext);

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const handleCreateAccount = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (!firstName || !lastName || !email || !password) {
      setError("Please fill out all fields.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${baseURL}/user`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          first_name: firstName,
          last_name: lastName,
        }),
      });

      if (!response.ok) {
        let message = `Account creation failed (${response.status})`;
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
      setFirstName("");
      setLastName("");
      setEmail("");
      setPassword("");

      setTimeout(() => {
        router.push("/");
      }, 1200);
    } catch (err) {
      console.error("Account creation failed:", err);
      setError(err?.message || "Account creation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-foreground text-text_color px-4">
      <form
        onSubmit={handleCreateAccount}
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
            Create account
          </h1>
        </div>

        <div className="space-y-4 w-full">
          <input
            type="text"
            placeholder="First name"
            value={firstName}
            onChange={(e) => setFirstName(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />

          <input
            type="text"
            placeholder="Last name"
            value={lastName}
            onChange={(e) => setLastName(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />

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
          {loading ? "Creating account..." : "Create account"}
        </button>

        <div className="mt-4 text-sm text-center text-text_color">
          Already have an account?{" "}
          <Link href="/" className="text-blue-600 hover:underline font-medium">
            Sign in
          </Link>
        </div>

        {error && (
          <p className="mt-4 text-sm text-center text-red-600">
            {error}
          </p>
        )}

        {success && (
          <p className="mt-4 text-sm text-center text-green-600">
            Account created successfully. Redirecting to sign in...
          </p>
        )}
      </form>
    </div>
  );
}
