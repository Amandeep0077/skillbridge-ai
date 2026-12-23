import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Search, Sparkles, Star } from "lucide-react";
import { profileApi, rolesApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export function RolesPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
  const [jdText, setJdText] = useState("");

  const { data: profile } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.getProfile,
  });

  const { data: roles = [] } = useQuery({
    queryKey: ["roles", search],
    queryFn: () => rolesApi.listRoles(search),
  });

  const activeRoleId = selectedRoleId ?? roles[0]?.id ?? null;

  const { data: roleDetail } = useQuery({
    queryKey: ["roleDetail", activeRoleId],
    queryFn: () => rolesApi.getRoleDetail(activeRoleId!),
    enabled: activeRoleId !== null,
  });

  const toggleTargetMutation = useMutation({
    mutationFn: (newIds: number[]) => profileApi.updateProfile({ target_role_ids: newIds }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["profile"] }),
  });

  const jdMutation = useMutation({
    mutationFn: () =>
      rolesApi.analyzeJD({
        job_description: jdText,
        target_role_id: activeRoleId ?? undefined,
      }),
  });

  const targetIds = profile?.target_role_ids || [];
  const isTarget = activeRoleId !== null && targetIds.includes(activeRoleId);

  const handleToggleTarget = () => {
    if (activeRoleId === null) return;
    const next = isTarget
      ? targetIds.filter((id) => id !== activeRoleId)
      : [...targetIds, activeRoleId];
    toggleTargetMutation.mutate(next);
  };

  const tierVariant = (tier: string) => {
    if (tier === "must_have") return "danger";
    if (tier === "important") return "info";
    return "default";
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Target Job Roles & Industry Skill Engine
        </h1>
        <p className="text-sm text-slate-500">
          Search 12+ technical career roles, inspect multi-source skill consensus, or analyze any
          pasted job description.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Searchable Role List */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base">Role Directory</CardTitle>
            <div className="relative mt-2">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <Input
                className="pl-9"
                placeholder="Search roles or skills..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </CardHeader>
          <CardContent className="space-y-2 max-h-[540px] overflow-y-auto">
            {roles.map((role) => {
              const selected = role.id === activeRoleId;
              const pinned = targetIds.includes(role.id);
              return (
                <button
                  key={role.id}
                  onClick={() => setSelectedRoleId(role.id)}
                  className={`w-full text-left rounded-lg border p-3 transition-colors ${
                    selected
                      ? "border-blue-500 bg-blue-50/70"
                      : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-slate-900">{role.title}</span>
                    {pinned && <Star className="h-3.5 w-3.5 text-amber-500 fill-amber-500" />}
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">{role.domain}</div>
                  <div className="flex gap-1.5 mt-2">
                    <Badge variant="danger">{role.must_have_count} Must-Have</Badge>
                    <Badge variant="info">{role.important_count} Important</Badge>
                  </div>
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Role Detail + Industry Consensus */}
        <div className="lg:col-span-2 space-y-6">
          {roleDetail && (
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <Badge variant="info" className="mb-2">
                      {roleDetail.domain}
                    </Badge>
                    <CardTitle className="text-xl">{roleDetail.title}</CardTitle>
                    <CardDescription className="mt-1">{roleDetail.description}</CardDescription>
                  </div>
                  <Button
                    variant={isTarget ? "secondary" : "default"}
                    size="sm"
                    onClick={handleToggleTarget}
                  >
                    {isTarget ? (
                      <>
                        <Check className="h-4 w-4 text-emerald-600" /> Target Role Selected
                      </>
                    ) : (
                      <>
                        <Star className="h-4 w-4" /> Set as Target Role
                      </>
                    )}
                  </Button>
                </div>
              </CardHeader>

              <CardContent className="space-y-5">
                <div className="grid sm:grid-cols-2 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                    <div className="font-semibold text-slate-700 mb-1">Experience Expectation</div>
                    <div className="text-slate-600">{roleDetail.experience_expectation}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                    <div className="font-semibold text-slate-700 mb-1">Industry Sources</div>
                    <div className="text-slate-600">{roleDetail.industry_sources.join(" • ")}</div>
                  </div>
                </div>

                <div>
                  <h4 className="text-sm font-semibold text-slate-800 mb-2">
                    Normalized Skill Requirements (Grouped by Priority Tier)
                  </h4>
                  <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                    {roleDetail.requirements.map((req) => (
                      <div
                        key={req.skill_id}
                        className="rounded-lg border border-slate-200 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-medium text-sm text-slate-900">
                              {req.skill_name}
                            </span>
                            <Badge variant={tierVariant(req.tier)}>
                              {req.tier.replace(/_/g, " ")}
                            </Badge>
                            <Badge variant="outline">
                              Target: {req.required_proficiency_label}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-500 mt-1">{req.rationale}</p>
                        </div>
                        <div className="text-xs text-slate-500 shrink-0 text-right">
                          <div>Consensus: {Math.round(req.source_consensus_score * 100)}%</div>
                          <div>{req.sources.join(", ")}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-lg bg-indigo-50/70 border border-indigo-200 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-900 mb-2">
                    <Sparkles className="h-4 w-4 text-indigo-600" />
                    AI-Suggested Adjacent Skills for {roleDetail.title}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {roleDetail.ai_suggested_skills.map((s) => (
                      <Badge key={s} variant="outline" className="bg-white">
                        + {s}
                      </Badge>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Module 3: Job Description Analyzer */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Industry Job Description Consensus Analyzer (Module 3)
              </CardTitle>
              <CardDescription>
                Paste any public job posting to extract & normalize skills and separate core
                industry standards from one-off optional requirements.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <textarea
                rows={4}
                className="w-full rounded-lg border border-slate-200 p-3 text-sm"
                placeholder="Paste a job description (e.g., 'We need a Backend Developer proficient in Python, FastAPI, PostgreSQL, REST APIs, Docker, Redis, and CI/CD...')"
                value={jdText}
                onChange={(e) => setJdText(e.target.value)}
              />
              <Button
                onClick={() => jdMutation.mutate()}
                disabled={jdText.trim().length < 20 || jdMutation.isPending}
              >
                {jdMutation.isPending ? "Analyzing..." : "Extract & Normalize Skills"}
              </Button>

              {jdMutation.data && (
                <div className="space-y-3 pt-2">
                  <div className="rounded-lg bg-slate-100 p-3 text-xs text-slate-700">
                    {jdMutation.data.consensus_summary}{" "}
                    <span className="text-slate-500">
                      (Engine: {jdMutation.data.llm_provider_used})
                    </span>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2">
                    {jdMutation.data.extracted_skills.map((item) => (
                      <div
                        key={item.skill_name}
                        className="rounded-lg border border-slate-200 p-2.5 text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-slate-900">{item.skill_name}</span>
                          <Badge variant={tierVariant(item.industry_tier)}>
                            {item.industry_tier.replace(/_/g, " ")}
                          </Badge>
                        </div>
                        <p className="text-slate-500">{item.note}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
