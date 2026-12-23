import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ShieldCheck, X, XCircle } from "lucide-react";
import { analysisApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { AssessmentSubmitResult } from "@/types";

export function SkillQuizModal({
  skillId,
  skillName,
  onClose,
}: {
  skillId: number;
  skillName: string;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<AssessmentSubmitResult | null>(null);

  const { data: assessment, isLoading, error } = useQuery({
    queryKey: ["assessment", skillId],
    queryFn: () => analysisApi.getAssessment(skillId),
  });

  const submitMutation = useMutation({
    mutationFn: (selectedAnswers: number[]) =>
      analysisApi.submitAssessment(skillId, selectedAnswers),
    onSuccess: (res) => {
      setResult(res);
      queryClient.invalidateQueries({ queryKey: ["studentSkills"] });
      queryClient.invalidateQueries({ queryKey: ["gapAnalysis"] });
    },
  });

  const handleSubmit = () => {
    if (!assessment) return;
    const ordered = assessment.questions.map((q) => answers[q.id] ?? -1);
    if (ordered.some((idx) => idx === -1)) return;
    submitMutation.mutate(ordered);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
      <div className="bg-white rounded-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto shadow-xl border border-slate-200 p-6">
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-blue-600" />
              <h2 className="text-lg font-bold text-slate-900">
                Skill Verification Quiz: {skillName}
              </h2>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Pass with 65%+ to convert your skill from Self-Reported to Verified.
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="py-4 space-y-5">
          {isLoading && <p className="text-sm text-slate-500">Loading verification questions...</p>}
          {error && (
            <p className="text-sm text-rose-600">
              No assessment quiz is currently available for {skillName}.
            </p>
          )}

          {assessment && !result && (
            <>
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>{assessment.title}</span>
                <Badge variant="info">{assessment.difficulty}</Badge>
              </div>
              {assessment.questions.map((q, qIdx) => (
                <div key={q.id} className="rounded-lg border border-slate-200 p-4 space-y-2.5">
                  <p className="font-medium text-sm text-slate-900">
                    {qIdx + 1}. {q.question}
                  </p>
                  <div className="space-y-2">
                    {q.options.map((opt, optIdx) => {
                      const selected = answers[q.id] === optIdx;
                      return (
                        <label
                          key={optIdx}
                          className={`flex items-center gap-2.5 rounded-lg border px-3 py-2 text-sm cursor-pointer transition-colors ${
                            selected
                              ? "border-blue-500 bg-blue-50 text-blue-900"
                              : "border-slate-200 hover:bg-slate-50"
                          }`}
                        >
                          <input
                            type="radio"
                            name={`q-${q.id}`}
                            checked={selected}
                            onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                          />
                          <span>{opt}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              ))}
              <div className="flex justify-end gap-2 pt-2">
                <Button variant="outline" onClick={onClose}>
                  Cancel
                </Button>
                <Button
                  onClick={handleSubmit}
                  disabled={
                    submitMutation.isPending ||
                    Object.keys(answers).length < assessment.questions.length
                  }
                >
                  {submitMutation.isPending ? "Grading..." : "Submit Verification Quiz"}
                </Button>
              </div>
            </>
          )}

          {result && (
            <div className="space-y-4">
              <div
                className={`rounded-lg p-4 border ${
                  result.passed
                    ? "bg-emerald-50 border-emerald-200"
                    : "bg-amber-50 border-amber-200"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="font-bold text-base">
                    {result.passed ? "Skill Verified!" : "Keep Practicing"}
                  </div>
                  <Badge variant={result.passed ? "success" : "warning"}>
                    Score: {result.score}% • Level: {result.awarded_proficiency_label}
                  </Badge>
                </div>
              </div>

              <div className="space-y-2">
                {result.feedback.map((fb, idx) => (
                  <div
                    key={fb.question_id}
                    className="rounded-lg border border-slate-200 p-3 text-sm space-y-1"
                  >
                    <div className="flex items-center gap-2 font-medium">
                      {fb.is_correct ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      ) : (
                        <XCircle className="h-4 w-4 text-rose-600" />
                      )}
                      <span>Question {idx + 1}</span>
                    </div>
                    <p className="text-slate-600 text-xs">{fb.explanation}</p>
                  </div>
                ))}
              </div>

              <div className="flex justify-end">
                <Button onClick={onClose}>Done</Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
