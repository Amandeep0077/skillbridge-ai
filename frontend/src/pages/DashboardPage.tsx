import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, Award, BookOpen, Compass, Map, ShieldCheck, Target } from "lucide-react";
import { analysisApi, profileApi, roadmapApi, rolesApi } from "@/lib/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/input";

export function DashboardPage() {
  const { data: profile } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.getProfile,
  });
  const { data: roles = [] } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.listRoles(),
  });
  const { data: studentSkills = [] } = useQuery({
    queryKey: ["studentSkills"],
    queryFn: profileApi.listStudentSkills,
  });
  const { data: roadmaps = [] } = useQuery({
    queryKey: ["roadmaps"],
    queryFn: roadmapApi.listRoadmaps,
  });

  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);

  useEffect(() => {
    if (selectedRoleId === null && profile && roles.length > 0) {
      setSelectedRoleId(profile.target_role_ids[0] || roles[0].id);
    }
  }, [profile, roles, selectedRoleId]);

  const { data: gap } = useQuery({
    queryKey: ["gapAnalysis", selectedRoleId],
    queryFn: () => analysisApi.getGapAnalysis(selectedRoleId!),
    enabled: selectedRoleId !== null,
  });

  const activeRoadmap = roadmaps.find((r) => r.role_id === selectedRoleId) || roadmaps[0];
  const verifiedSkillsCount = studentSkills.filter((s) => s.verification_status === "verified").length;

  const pieData = gap
    ? [
        { name: "Matched", value: gap.matched_count, color: "#10b981" },
        { name: "Gap (Needs Depth)", value: gap.gap_count, color: "#f59e0b" },
        { name: "Missing", value: gap.missing_count, color: "#ef4444" },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome, {profile?.full_name || "Student"}
          </h1>
          <p className="text-sm text-slate-500">
            Track career readiness, skill verification, and your personalized learning roadmap.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            value={selectedRoleId ?? ""}
            onChange={(e) => setSelectedRoleId(Number(e.target.value))}
          >
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                Target: {r.title}
              </option>
            ))}
          </select>
          <Link to="/gap-analysis">
            <Button size="sm">
              Full Analysis <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Role Readiness</span>
              <Target className="h-4 w-4 text-blue-600" />
            </CardDescription>
            <CardTitle className="text-3xl text-blue-600">
              {gap ? `${gap.overall_readiness_score}%` : "--"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Progress value={gap?.overall_readiness_score || 0} />
            <p className="text-xs text-slate-500 mt-2">
              {gap?.role_title || "Select a target role"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Verified Readiness</span>
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
            </CardDescription>
            <CardTitle className="text-3xl text-emerald-600">
              {gap ? `${gap.verified_readiness_score}%` : "--"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-slate-500">
              {verifiedSkillsCount} of {studentSkills.length} listed skills quiz-verified
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Skill Gaps to Close</span>
              <Compass className="h-4 w-4 text-amber-600" />
            </CardDescription>
            <CardTitle className="text-3xl text-slate-900">
              {gap ? gap.gap_count + gap.missing_count : "--"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-slate-500">
              {gap ? `${gap.missing_count} missing • ${gap.gap_count} weak` : "Loading..."}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center justify-between">
              <span>Roadmap Progress</span>
              <Map className="h-4 w-4 text-indigo-600" />
            </CardDescription>
            <CardTitle className="text-3xl text-indigo-600">
              {activeRoadmap ? `${activeRoadmap.progress_percent}%` : "Not Started"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-slate-500">
              {activeRoadmap
                ? `${activeRoadmap.completed_items}/${activeRoadmap.total_items} milestones completed`
                : "Generate a personalized roadmap"}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Readiness by Competency Category</CardTitle>
            <CardDescription>
              How your current skill profile aligns across {gap?.role_title || "target role"} domains
            </CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            {gap && gap.category_breakdown.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={gap.category_breakdown} margin={{ top: 10, right: 16, left: 0, bottom: 20 }}>
                  <XAxis dataKey="category" tick={{ fontSize: 12 }} interval={0} angle={-12} textAnchor="end" />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v: any) => [`${v}%`, "Readiness"]} />
                  <Bar dataKey="readiness_percent" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                Select a role to view category readiness.
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Skill Status Split</CardTitle>
            <CardDescription>Matched vs Gap vs Missing skills</CardDescription>
          </CardHeader>
          <CardContent className="h-72 flex flex-col items-center justify-center">
            {gap ? (
              <>
                <ResponsiveContainer width="100%" height={190}>
                  <PieChart>
                    <Pie
                      data={pieData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={48}
                      outerRadius={76}
                      paddingAngle={3}
                    >
                      {pieData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
                <div className="flex flex-wrap justify-center gap-3 text-xs">
                  {pieData.map((d) => (
                    <span key={d.name} className="flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                      {d.name}: <strong>{d.value}</strong>
                    </span>
                  ))}
                </div>
              </>
            ) : null}
          </CardContent>
        </Card>
      </div>

      {/* AI Insight & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="border-blue-100 bg-blue-50/40">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-blue-900">
              <Award className="h-5 w-5 text-blue-600" />
              AI Career Coach Insight
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-slate-700">
            <p>{gap?.ai_insight || "Add your existing skills to receive tailored career guidance."}</p>
            {gap?.resume_note && (
              <div className="rounded-lg bg-white border border-amber-200 p-3 text-xs text-amber-800">
                {gap.resume_note}
              </div>
            )}
            <div className="flex flex-wrap gap-2 pt-1">
              <Link to="/profile">
                <Button size="sm" variant="outline">
                  Verify Skills via Quiz
                </Button>
              </Link>
              <Link to="/roadmap">
                <Button size="sm">Open Learning Roadmap</Button>
              </Link>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-slate-700" />
              Your Target Roles
            </CardTitle>
            <CardDescription>Roles saved in your student profile</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap gap-2">
              {(profile?.target_role_ids || []).map((rid) => {
                const role = roles.find((r) => r.id === rid);
                return role ? (
                  <Badge key={rid} variant="info" className="px-3 py-1 text-xs">
                    {role.title}
                  </Badge>
                ) : null;
              })}
              {(profile?.target_role_ids || []).length === 0 && (
                <p className="text-sm text-slate-500">No target roles pinned yet.</p>
              )}
            </div>
            <Link to="/roles" className="inline-block">
              <Button variant="outline" size="sm">
                Explore All 12+ Job Roles
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
