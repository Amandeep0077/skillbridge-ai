import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { AlertTriangle, CheckCircle2, Map, ShieldCheck, Sparkles } from "lucide-react";
import { analysisApi, profileApi, roadmapApi, rolesApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SkillQuizModal } from "@/components/SkillQuizModal";

export function GapAnalysisPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [roleId, setRoleId] = useState<number | null>(null);
  const [quizTarget, setQuizTarget] = useState<{ id: number; name: string } | null>(null);

  const { data: profile } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.getProfile,
  });
  const { data: roles = [] } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.listRoles(),
  });

  useEffect(() => {
    if (roleId === null && profile && roles.length > 0) {
      setRoleId(profile.target_role_ids[0] || roles[0].id);
    }
  }, [profile, roles, roleId]);

  const { data: gap, isLoading } = useQuery({
    queryKey: ["gapAnalysis", roleId],
    queryFn: () => analysisApi.getGapAnalysis(roleId!),
    enabled: roleId !== null,
  });

  const genRoadmapMutation = useMutation({
    mutationFn: () => roadmapApi.generateRoadmap(roleId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadmaps"] });
      navigate("/roadmap");
    },
  });

  const statusBadge = (status: string) => {
    if (status === "Matched") return <Badge variant="success">Matched</Badge>;
    if (status === "Gap") return <Badge variant="warning">Gap</Badge>;
    return <Badge variant="danger">Missing</Badge>;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI-Powered Skill Gap Analysis</h1>
          <p className="text-sm text-slate-500">
            Semantic skill comparison distinguishing self-reported skills from verified proficiency.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            value={roleId ?? ""}
            onChange={(e) => setRoleId(Number(e.target.value))}
          >
            {roles.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
          </select>
          <Button
            onClick={() => genRoadmapMutation.mutate()}
            disabled={!roleId || genRoadmapMutation.isPending}
          >
            <Map className="h-4 w-4" />
            {genRoadmapMutation.isPending ? "Generating..." : "Build Personalized Roadmap"}
          </Button>
        </div>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Running semantic gap analysis...</p>}

      {gap && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle>{gap.role_title} Readiness Summary</CardTitle>
                    <CardDescription>{gap.ai_insight}</CardDescription>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-3xl font-extrabold text-blue-600">
                      {gap.overall_readiness_score}%
                    </div>
                    <div className="text-xs text-emerald-600 font-medium">
                      {gap.verified_readiness_score}% verified
                    </div>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3">
                    <div className="text-xl font-bold text-emerald-700">{gap.matched_count}</div>
                    <div className="text-xs text-emerald-700">Matched Skills</div>
                  </div>
                  <div className="rounded-lg bg-amber-50 border border-amber-200 p-3">
                    <div className="text-xl font-bold text-amber-700">{gap.gap_count}</div>
                    <div className="text-xs text-amber-700">Weak / Gap Skills</div>
                  </div>
                  <div className="rounded-lg bg-rose-50 border border-rose-200 p-3">
                    <div className="text-xl font-bold text-rose-700">{gap.missing_count}</div>
                    <div className="text-xs text-rose-700">Missing Skills</div>
                  </div>
                </div>

                <div className="rounded-lg bg-amber-50/70 border border-amber-200 p-3 text-xs text-amber-900 flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>{gap.resume_note}</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Competency Radar</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={gap.category_breakdown}>
                    <PolarGrid />
                    <PolarAngleAxis dataKey="category" tick={{ fontSize: 10 }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={false} />
                    <Radar
                      dataKey="readiness_percent"
                      stroke="#2563eb"
                      fill="#3b82f6"
                      fillOpacity={0.35}
                    />
                    <Tooltip formatter={(v: any) => [`${v}%`, "Readiness"]} />
                  </RadarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Detailed Comparison Table */}
          <Card>
            <CardHeader>
              <CardTitle>Skill-by-Skill Breakdown</CardTitle>
              <CardDescription>
                Includes semantic similarity, verification status, and rationale for {gap.role_title}
              </CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-3 pr-4">Skill</th>
                    <th className="py-3 pr-4">Student Level</th>
                    <th className="py-3 pr-4">Required Level</th>
                    <th className="py-3 pr-4">Status</th>
                    <th className="py-3 pr-4">Verification</th>
                    <th className="py-3 pr-4">Priority</th>
                    <th className="py-3">Why Required & Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {gap.items.map((item) => (
                    <tr key={item.skill_id} className="align-top">
                      <td className="py-3.5 pr-4">
                        <div className="font-semibold text-slate-900">{item.skill_name}</div>
                        <div className="text-xs text-slate-400">
                          {item.tier.replace(/_/g, " ")}
                          {item.matched_via === "semantic" && (
                            <span className="ml-1.5 text-blue-600">
                              • semantic ({Math.round(item.semantic_similarity * 100)}%)
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3.5 pr-4 text-slate-700">{item.student_level_label}</td>
                      <td className="py-3.5 pr-4 font-medium text-slate-900">
                        {item.required_level_label}
                      </td>
                      <td className="py-3.5 pr-4">{statusBadge(item.status)}</td>
                      <td className="py-3.5 pr-4">
                        {item.verification_status === "verified" ? (
                          <Badge variant="success">
                            <ShieldCheck className="h-3 w-3" /> Verified
                          </Badge>
                        ) : item.verification_status === "self_reported" ? (
                          <Badge variant="warning">Self-Reported</Badge>
                        ) : (
                          <Badge variant="outline">None</Badge>
                        )}
                      </td>
                      <td className="py-3.5 pr-4">
                        <Badge
                          variant={
                            item.priority === "Critical"
                              ? "danger"
                              : item.priority === "Mastered"
                              ? "success"
                              : "default"
                          }
                        >
                          {item.priority}
                        </Badge>
                      </td>
                      <td className="py-3.5 text-xs text-slate-600 max-w-sm space-y-1.5">
                        <p>{item.why_required}</p>
                        {item.has_assessment && item.verification_status !== "verified" && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              setQuizTarget({ id: item.skill_id, name: item.skill_name })
                            }
                          >
                            <Sparkles className="h-3 w-3" /> Take Verification Quiz
                          </Button>
                        )}
                        {item.status === "Matched" && item.verification_status === "verified" && (
                          <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Role Requirement Verified
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}

      {quizTarget && (
        <SkillQuizModal
          skillId={quizTarget.id}
          skillName={quizTarget.name}
          onClose={() => setQuizTarget(null)}
        />
      )}
    </div>
  );
}
