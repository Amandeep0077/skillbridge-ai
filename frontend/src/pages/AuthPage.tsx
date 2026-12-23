import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Compass, Layers, ShieldCheck, Sparkles } from "lucide-react";
import { authApi } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function AuthPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [educationLevel, setEducationLevel] = useState("Bachelor's in Computer Science");
  const [college, setCollege] = useState("");
  const [gradYear, setGradYear] = useState("2027");
  const [academicYear, setAcademicYear] = useState("3rd Year");
  const [domain, setDomain] = useState("Backend & AI Engineering");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const { setSession } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") {
        const res = await authApi.login({ email, password });
        setSession(res.access_token, res.user);
      } else {
        const res = await authApi.register({
          full_name: fullName,
          email,
          password,
          education_level: educationLevel,
          college_university: college || undefined,
          graduation_year: gradYear ? Number(gradYear) : undefined,
          current_academic_year: academicYear || undefined,
          preferred_career_domain: domain || undefined,
        });
        setSession(res.access_token, res.user);
      }
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Authentication failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setError("");
    setLoading(true);
    try {
      const res = await authApi.login({
        email: "alex.student@skillbridge.ai",
        password: "Student123!",
      });
      setSession(res.access_token, res.user);
      navigate("/dashboard");
    } catch {
      setError("Demo login failed. Ensure the backend server is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-blue-950 flex items-center justify-center p-4 md:p-8">
      <div className="max-w-5xl w-full grid md:grid-cols-2 gap-8 items-center">
        {/* Left Hero */}
        <div className="text-white space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full bg-blue-500/20 border border-blue-400/30 px-3 py-1 text-xs font-medium text-blue-200">
            <Sparkles className="h-3.5 w-3.5" />
            Open-Source AI Career Intelligence
          </div>
          <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight leading-tight">
            Bridge the Gap Between What You Learn & What Industry Hires.
          </h1>
          <p className="text-slate-300 text-sm md:text-base leading-relaxed">
            SkillBridge AI compares your verified and self-assessed skills against multi-source
            industry requirements using semantic embeddings and open-weight LLMs — then builds a
            dynamic, free-resource learning roadmap.
          </p>

          <div className="grid gap-3 pt-2 text-sm text-slate-200">
            <div className="flex items-start gap-3">
              <Compass className="h-5 w-5 text-blue-400 shrink-0 mt-0.5" />
              <span>Semantic skill matching across 12+ technical career paths</span>
            </div>
            <div className="flex items-start gap-3">
              <ShieldCheck className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
              <span>Separates self-reported & resume mentions from quiz-verified skills</span>
            </div>
            <div className="flex items-start gap-3">
              <Layers className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
              <span>Curated 100% free resources (MDN, freeCodeCamp, CS50, MIT OCW, HF Learn)</span>
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <Card className="shadow-2xl border-slate-200">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>{mode === "login" ? "Welcome Back" : "Create Student Profile"}</CardTitle>
              <div className="flex rounded-lg bg-slate-100 p-1 text-xs">
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className={`px-3 py-1 rounded-md font-medium ${
                    mode === "login" ? "bg-white shadow text-slate-900" : "text-slate-600"
                  }`}
                >
                  Login
                </button>
                <button
                  type="button"
                  onClick={() => setMode("register")}
                  className={`px-3 py-1 rounded-md font-medium ${
                    mode === "register" ? "bg-white shadow text-slate-900" : "text-slate-600"
                  }`}
                >
                  Register
                </button>
              </div>
            </div>
            <CardDescription>
              {mode === "login"
                ? "Sign in to inspect your skill gaps and personalized roadmap."
                : "Set up your academic profile and target career path."}
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            <form onSubmit={handleSubmit} className="space-y-3">
              {mode === "register" && (
                <>
                  <Input
                    placeholder="Full Name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <Input
                      placeholder="Education (e.g., B.Tech CS)"
                      value={educationLevel}
                      onChange={(e) => setEducationLevel(e.target.value)}
                      required
                    />
                    <Input
                      placeholder="Academic Year (e.g., 3rd Year)"
                      value={academicYear}
                      onChange={(e) => setAcademicYear(e.target.value)}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <Input
                      placeholder="College / University (optional)"
                      value={college}
                      onChange={(e) => setCollege(e.target.value)}
                    />
                    <Input
                      type="number"
                      placeholder="Graduation Year"
                      value={gradYear}
                      onChange={(e) => setGradYear(e.target.value)}
                    />
                  </div>
                  <Input
                    placeholder="Preferred Career Domain"
                    value={domain}
                    onChange={(e) => setDomain(e.target.value)}
                  />
                </>
              )}

              <Input
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <Input
                type="password"
                placeholder="Password (min 6 chars)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />

              {error && (
                <div className="text-xs text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-2.5">
                  {error}
                </div>
              )}

              <Button type="submit" className="w-full" disabled={loading}>
                {loading
                  ? "Please wait..."
                  : mode === "login"
                  ? "Sign In"
                  : "Create Account & Continue"}
              </Button>
            </form>

            <div className="relative py-1">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-slate-200" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-white px-2 text-slate-400">Instant Preview</span>
              </div>
            </div>

            <Button
              type="button"
              variant="outline"
              className="w-full"
              onClick={handleDemoLogin}
              disabled={loading}
            >
              Try Demo Student Account (Alex Rivera)
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
