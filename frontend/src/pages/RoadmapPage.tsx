import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { profileApi, roadmapApi, rolesApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/input";
import type { RoadmapItem } from "@/types";

export function RoadmapPage() {
  const queryClient = useQueryClient();
  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
  const [expandedIds, setExpandedIds] = useState<Record<number, boolean>>({});

  const { data: profile } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.getProfile,
  });
  const { data: roles = [] } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.listRoles(),
  });
  const { data: roadmaps = [] } = useQuery({
    queryKey: ["roadmaps"],
    queryFn: roadmapApi.listRoadmaps,
  });

  useEffect(() => {
    if (selectedRoleId === null && roles.length > 0) {
      setSelectedRoleId(roadmaps[0]?.role_id || profile?.target_role_ids[0] || roles[0].id);
    }
  }, [roadmaps, profile, roles, selectedRoleId]);

  const activeRoadmap = roadmaps.find((r) => r.role_id === selectedRoleId);

  const generateMutation = useMutation({
    mutationFn: () => roadmapApi.generateRoadmap(selectedRoleId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadmaps"] });
      queryClient.invalidateQueries({ queryKey: ["gapAnalysis"] });
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ itemId, status }: { itemId: number; status: "pending" | "in_progress" | "completed" }) =>
      roadmapApi.updateItemStatus(itemId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadmaps"] });
      queryClient.invalidateQueries({ queryKey: ["gapAnalysis"] });
      queryClient.invalidateQueries({ queryKey: ["studentSkills"] });
    },
  });

  // Group roadmap items by phase
  const phasesMap = new Map<number, { title: string; items: RoadmapItem[] }>();
  if (activeRoadmap) {
    for (const item of activeRoadmap.items) {
      if (!phasesMap.has(item.phase_number)) {
        phasesMap.set(item.phase_number, { title: item.phase_title, items: [] });
      }
      phasesMap.get(item.phase_number)!.items.push(item);
    }
  }
  const phases = Array.from(phasesMap.entries()).sort((a, b) => a[0] - b[0]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Personalized AI Learning Roadmap
          </h1>
          <p className="text-sm text-slate-500">
            Dynamically tailored to your exact skill gaps, prerequisites, and free learning
            resources.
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
                {r.title}
              </option>
            ))}
          </select>
          <Button
            onClick={() => generateMutation.mutate()}
            disabled={!selectedRoleId || generateMutation.isPending}
          >
            <RefreshCw className={`h-4 w-4 ${generateMutation.isPending ? "animate-spin" : ""}`} />
            {activeRoadmap ? "Regenerate Roadmap" : "Generate Roadmap"}
          </Button>
        </div>
      </div>

      {!activeRoadmap ? (
        <Card className="text-center py-12">
          <CardContent className="space-y-4">
            <Sparkles className="h-10 w-10 text-blue-600 mx-auto" />
            <h3 className="text-lg font-semibold">No Roadmap Generated Yet for This Role</h3>
            <p className="text-sm text-slate-500 max-w-md mx-auto">
              Click "Generate Roadmap" to analyze your skill gaps and build a phased study plan
              with exercises, mini-projects, and free resources.
            </p>
            <Button onClick={() => generateMutation.mutate()} disabled={!selectedRoleId}>
              Generate Personalized Roadmap
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          {/* Roadmap Progress Overview */}
          <Card className="border-blue-100 bg-gradient-to-r from-white to-blue-50/50">
            <CardHeader>
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <Badge variant="info">{activeRoadmap.role_title}</Badge>
                    <Badge variant="outline">Mode: {activeRoadmap.generation_mode}</Badge>
                  </div>
                  <CardTitle>{activeRoadmap.role_title} Learning Path</CardTitle>
                  <CardDescription className="mt-1">{activeRoadmap.summary}</CardDescription>
                </div>
                <div className="flex gap-6 shrink-0">
                  <div>
                    <div className="text-xs text-slate-500">Live Readiness</div>
                    <div className="text-2xl font-bold text-blue-600">
                      {activeRoadmap.readiness_score}%
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500">Est. Study Time</div>
                    <div className="text-2xl font-bold text-slate-900">
                      {activeRoadmap.total_estimated_hours}h
                    </div>
                  </div>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-xs text-slate-600">
                <span>
                  {activeRoadmap.completed_items} of {activeRoadmap.total_items} modules completed
                </span>
                <span>{activeRoadmap.progress_percent}%</span>
              </div>
              <Progress value={activeRoadmap.progress_percent} />
            </CardContent>
          </Card>

          {/* Phases */}
          <div className="space-y-6">
            {phases.map(([phaseNum, group]) => (
              <div key={phaseNum} className="space-y-3">
                <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
                  <span className="h-6 w-6 rounded-full bg-blue-600 text-white text-xs flex items-center justify-center">
                    {phaseNum}
                  </span>
                  {group.title}
                </h2>

                <div className="space-y-3">
                  {group.items.map((item) => {
                    const expanded = !!expandedIds[item.id];
                    return (
                      <Card
                        key={item.id}
                        className={
                          item.status === "completed"
                            ? "border-emerald-200 bg-emerald-50/20"
                            : ""
                        }
                      >
                        <CardHeader className="pb-3">
                          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                            <div className="space-y-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="font-semibold text-base text-slate-900">
                                  {item.skill_name}
                                </span>
                                <Badge
                                  variant={
                                    item.priority === "Critical"
                                      ? "danger"
                                      : item.priority === "High"
                                      ? "warning"
                                      : "info"
                                  }
                                >
                                  {item.priority} Priority
                                </Badge>
                                <Badge variant="outline">
                                  {item.current_proficiency_label} → {item.target_proficiency_label}
                                </Badge>
                                <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                                  <Clock className="h-3.5 w-3.5" /> {item.estimated_hours} hrs
                                </span>
                              </div>
                              <p className="text-xs text-slate-600">{item.why_important}</p>
                            </div>

                            <div className="flex items-center gap-2 shrink-0">
                              <select
                                className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs font-medium"
                                value={item.status}
                                onChange={(e) =>
                                  statusMutation.mutate({
                                    itemId: item.id,
                                    status: e.target.value as
                                      | "pending"
                                      | "in_progress"
                                      | "completed",
                                  })
                                }
                              >
                                <option value="pending">Pending</option>
                                <option value="in_progress">In Progress</option>
                                <option value="completed">Completed</option>
                              </select>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() =>
                                  setExpandedIds((prev) => ({
                                    ...prev,
                                    [item.id]: !prev[item.id],
                                  }))
                                }
                              >
                                {expanded ? (
                                  <>
                                    Hide Plan <ChevronUp className="h-4 w-4" />
                                  </>
                                ) : (
                                  <>
                                    View Details <ChevronDown className="h-4 w-4" />
                                  </>
                                )}
                              </Button>
                            </div>
                          </div>
                        </CardHeader>

                        {expanded && (
                          <CardContent className="border-t border-slate-100 pt-4 grid md:grid-cols-2 gap-5 text-xs">
                            <div className="space-y-3">
                              {item.prerequisites.length > 0 && (
                                <div>
                                  <div className="font-semibold text-slate-800 mb-1">
                                    Prerequisites
                                  </div>
                                  <div className="flex flex-wrap gap-1">
                                    {item.prerequisites.map((p) => (
                                      <Badge key={p} variant="outline">
                                        {p}
                                      </Badge>
                                    ))}
                                  </div>
                                </div>
                              )}

                              <div>
                                <div className="font-semibold text-slate-800 mb-1">
                                  Recommended Learning Sequence
                                </div>
                                <ul className="space-y-1 text-slate-600">
                                  {item.learning_sequence.map((step, i) => (
                                    <li key={i}>{step}</li>
                                  ))}
                                </ul>
                              </div>

                              <div>
                                <div className="font-semibold text-slate-800 mb-1">
                                  Practical Exercises
                                </div>
                                <ul className="list-disc list-inside space-y-1 text-slate-600">
                                  {item.exercises.map((ex, i) => (
                                    <li key={i}>{ex}</li>
                                  ))}
                                </ul>
                              </div>
                            </div>

                            <div className="space-y-3">
                              <div>
                                <div className="font-semibold text-slate-800 mb-1">
                                  Mini-Projects
                                </div>
                                <ul className="list-disc list-inside space-y-1 text-slate-600">
                                  {item.mini_projects.map((mp, i) => (
                                    <li key={i}>{mp}</li>
                                  ))}
                                </ul>
                              </div>

                              <div>
                                <div className="font-semibold text-slate-800 mb-1">
                                  Assessment Criteria
                                </div>
                                <ul className="space-y-1 text-slate-600">
                                  {item.assessment_criteria.map((ac, i) => (
                                    <li key={i} className="flex items-start gap-1.5">
                                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 shrink-0 mt-0.5" />
                                      <span>{ac}</span>
                                    </li>
                                  ))}
                                </ul>
                              </div>

                              {item.resources.length > 0 && (
                                <div>
                                  <div className="font-semibold text-slate-800 mb-1">
                                    Free Recommended Resources
                                  </div>
                                  <div className="space-y-1.5">
                                    {item.resources.map((res) => (
                                      <a
                                        key={res.id}
                                        href={res.url}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="flex items-center justify-between rounded-md border border-slate-200 bg-white px-2.5 py-1.5 hover:border-blue-400 transition-colors"
                                      >
                                        <div>
                                          <div className="font-medium text-blue-700">
                                            {res.title}
                                          </div>
                                          <div className="text-[11px] text-slate-500">
                                            {res.platform} • {res.difficulty} • {res.resource_type}
                                          </div>
                                        </div>
                                        <ExternalLink className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                                      </a>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          </CardContent>
                        )}
                      </Card>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
