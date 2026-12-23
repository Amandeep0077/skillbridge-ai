import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Save, ShieldCheck, Trash2 } from "lucide-react";
import { profileApi } from "@/lib/api";
import { PROFICIENCY_OPTIONS } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { SkillQuizModal } from "@/components/SkillQuizModal";

export function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.getProfile,
  });
  const { data: studentSkills = [] } = useQuery({
    queryKey: ["studentSkills"],
    queryFn: profileApi.listStudentSkills,
  });
  const { data: catalogSkills = [] } = useQuery({
    queryKey: ["catalogSkills"],
    queryFn: () => profileApi.listCatalogSkills(),
  });

  const [fullName, setFullName] = useState("");
  const [education, setEducation] = useState("");
  const [college, setCollege] = useState("");
  const [gradYear, setGradYear] = useState("");
  const [academicYear, setAcademicYear] = useState("");
  const [domain, setDomain] = useState("");
  const [bio, setBio] = useState("");
  const [projectsText, setProjectsText] = useState("");
  const [expText, setExpText] = useState("");
  const [saveMsg, setSaveMsg] = useState("");

  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillProf, setNewSkillProf] = useState(2);
  const [quizTarget, setQuizTarget] = useState<{ id: number; name: string } | null>(null);

  useEffect(() => {
    if (profile) {
      setFullName(profile.full_name || "");
      setEducation(profile.education_level || "");
      setCollege(profile.college_university || "");
      setGradYear(profile.graduation_year ? String(profile.graduation_year) : "");
      setAcademicYear(profile.current_academic_year || "");
      setDomain(profile.preferred_career_domain || "");
      setBio(profile.bio || "");
      setProjectsText(
        (profile.previous_projects || [])
          .map((p) => `${p.title} | ${(p.tech_stack || []).join(", ")} | ${p.description}`)
          .join("\n")
      );
      setExpText(
        (profile.experience || [])
          .map((e) => `${e.role} | ${e.organization} | ${e.duration} | ${e.highlights}`)
          .join("\n")
      );
    }
  }, [profile]);

  const updateProfileMutation = useMutation({
    mutationFn: profileApi.updateProfile,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      setSaveMsg("Profile updated successfully!");
      setTimeout(() => setSaveMsg(""), 3000);
    },
  });

  const upsertSkillMutation = useMutation({
    mutationFn: profileApi.upsertStudentSkill,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["studentSkills"] });
      queryClient.invalidateQueries({ queryKey: ["gapAnalysis"] });
      setNewSkillName("");
    },
  });

  const deleteSkillMutation = useMutation({
    mutationFn: profileApi.deleteStudentSkill,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["studentSkills"] });
      queryClient.invalidateQueries({ queryKey: ["gapAnalysis"] });
    },
  });

  const handleSaveProfile = (e: React.FormEvent) => {
    e.preventDefault();
    const parsedProjects = projectsText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [title, tech = "", description = ""] = line.split("|").map((s) => s.trim());
        return {
          title,
          tech_stack: tech
            .split(",")
            .map((t) => t.trim())
            .filter(Boolean),
          description,
        };
      });

    const parsedExp = expText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [role, organization = "", duration = "", highlights = ""] = line
          .split("|")
          .map((s) => s.trim());
        return { role, organization, duration, highlights };
      });

    updateProfileMutation.mutate({
      full_name: fullName,
      education_level: education,
      college_university: college || null,
      graduation_year: gradYear ? Number(gradYear) : null,
      current_academic_year: academicYear || null,
      preferred_career_domain: domain || null,
      bio: bio || null,
      previous_projects: parsedProjects,
      experience: parsedExp,
    });
  };

  const handleAddSkill = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkillName.trim()) return;
    upsertSkillMutation.mutate({
      skill_name: newSkillName.trim(),
      self_proficiency: newSkillProf,
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Student Profile & Skills</h1>
        <p className="text-sm text-slate-500">
          Keep your academic background, projects, and skill proficiencies accurate. Verify skills
          via short practical quizzes.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Academic & Experience Profile */}
        <Card>
          <CardHeader>
            <CardTitle>Academic & Background Details</CardTitle>
            <CardDescription>Update your profile at any time</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveProfile} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-slate-600">Full Name</label>
                  <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
                </div>
                <div>
                  <label className="text-xs font-medium text-slate-600">Education Level</label>
                  <Input value={education} onChange={(e) => setEducation(e.target.value)} />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div className="col-span-2">
                  <label className="text-xs font-medium text-slate-600">College / University</label>
                  <Input value={college} onChange={(e) => setCollege(e.target.value)} />
                </div>
                <div>
                  <label className="text-xs font-medium text-slate-600">Grad Year</label>
                  <Input
                    type="number"
                    value={gradYear}
                    onChange={(e) => setGradYear(e.target.value)}
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-slate-600">Academic Year</label>
                  <Input value={academicYear} onChange={(e) => setAcademicYear(e.target.value)} />
                </div>
                <div>
                  <label className="text-xs font-medium text-slate-600">Preferred Domain</label>
                  <Input value={domain} onChange={(e) => setDomain(e.target.value)} />
                </div>
              </div>

              <div>
                <label className="text-xs font-medium text-slate-600">
                  Projects (one per line: Title | Tech1, Tech2 | Description)
                </label>
                <textarea
                  rows={3}
                  className="w-full rounded-lg border border-slate-200 p-2.5 text-sm"
                  value={projectsText}
                  onChange={(e) => setProjectsText(e.target.value)}
                />
              </div>

              <div>
                <label className="text-xs font-medium text-slate-600">
                  Internships / Experience (one per line: Role | Org | Duration | Highlights)
                </label>
                <textarea
                  rows={2}
                  className="w-full rounded-lg border border-slate-200 p-2.5 text-sm"
                  value={expText}
                  onChange={(e) => setExpText(e.target.value)}
                />
              </div>

              <div>
                <label className="text-xs font-medium text-slate-600">Career Bio</label>
                <textarea
                  rows={2}
                  className="w-full rounded-lg border border-slate-200 p-2.5 text-sm"
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                />
              </div>

              <div className="flex items-center justify-between pt-2">
                <span className="text-xs text-emerald-600 font-medium">{saveMsg}</span>
                <Button type="submit" disabled={updateProfileMutation.isPending}>
                  <Save className="h-4 w-4" />
                  {updateProfileMutation.isPending ? "Saving..." : "Save Profile"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Skills Self-Assessment & Verification */}
        <Card>
          <CardHeader>
            <CardTitle>Technical Skills & Proficiency</CardTitle>
            <CardDescription>
              Self-assess your skills or take a quick verification quiz. Aliases like "Postgres" or
              "ReactJS" resolve semantically.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleAddSkill} className="flex flex-col sm:flex-row gap-2">
              <div className="flex-1">
                <Input
                  list="catalog-skills-list"
                  placeholder="Add skill (e.g. Python, Postgres, Docker)"
                  value={newSkillName}
                  onChange={(e) => setNewSkillName(e.target.value)}
                />
                <datalist id="catalog-skills-list">
                  {catalogSkills.map((s) => (
                    <option key={s.id} value={s.canonical_name} />
                  ))}
                </datalist>
              </div>
              <select
                className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
                value={newSkillProf}
                onChange={(e) => setNewSkillProf(Number(e.target.value))}
              >
                {PROFICIENCY_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
              <Button type="submit" disabled={upsertSkillMutation.isPending}>
                <Plus className="h-4 w-4" /> Add
              </Button>
            </form>

            <div className="divide-y divide-slate-100 max-h-[440px] overflow-y-auto pr-1">
              {studentSkills.map((ss) => (
                <div
                  key={ss.id}
                  className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-sm text-slate-900">
                        {ss.canonical_name}
                      </span>
                      {ss.verification_status === "verified" ? (
                        <Badge variant="success">
                          <ShieldCheck className="h-3 w-3" /> Verified ({ss.assessment_score}%)
                        </Badge>
                      ) : (
                        <Badge variant="warning">Self-Reported</Badge>
                      )}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      Level: <strong>{ss.verified_proficiency_label || ss.self_proficiency_label}</strong>{" "}
                      • {ss.category.replace("_", " ")}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <select
                      className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs"
                      value={ss.self_proficiency}
                      onChange={(e) =>
                        upsertSkillMutation.mutate({
                          skill_name: ss.canonical_name,
                          self_proficiency: Number(e.target.value),
                        })
                      }
                    >
                      {PROFICIENCY_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>
                          {o.label}
                        </option>
                      ))}
                    </select>

                    {ss.has_assessment && (
                      <Button
                        size="sm"
                        variant={ss.verification_status === "verified" ? "outline" : "default"}
                        onClick={() => setQuizTarget({ id: ss.skill_id, name: ss.canonical_name })}
                      >
                        {ss.verification_status === "verified" ? "Retake Quiz" : "Verify"}
                      </Button>
                    )}

                    <button
                      type="button"
                      className="p-1.5 text-slate-400 hover:text-rose-600"
                      onClick={() => deleteSkillMutation.mutate(ss.skill_id)}
                      title="Remove skill"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
              {studentSkills.length === 0 && (
                <p className="text-sm text-slate-500 py-6 text-center">
                  No skills added yet. Add your current skills above!
                </p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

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
