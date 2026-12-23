import axios from "axios";
import type {
  AssessmentSubmitResult,
  GapAnalysisResponse,
  JDAnalysisResponse,
  JobRoleDetail,
  JobRoleSummary,
  LearningResource,
  Roadmap,
  SkillAssessment,
  SkillCatalogItem,
  StudentProfile,
  StudentSkill,
  TokenResponse,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("skillbridge_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  register: async (payload: {
    full_name: string;
    email: string;
    password: string;
    education_level: string;
    college_university?: string;
    graduation_year?: number;
    current_academic_year?: string;
    preferred_career_domain?: string;
  }) => {
    const { data } = await apiClient.post<TokenResponse>("/auth/register", payload);
    return data;
  },
  login: async (payload: { email: string; password: string }) => {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    return data;
  },
  logout: async () => {
    await apiClient.post("/auth/logout");
  },
};

export const profileApi = {
  getProfile: async () => {
    const { data } = await apiClient.get<StudentProfile>("/profile");
    return data;
  },
  updateProfile: async (payload: Partial<StudentProfile>) => {
    const { data } = await apiClient.put<StudentProfile>("/profile", payload);
    return data;
  },
  listCatalogSkills: async (q?: string) => {
    const { data } = await apiClient.get<SkillCatalogItem[]>("/skills", {
      params: q ? { q } : undefined,
    });
    return data;
  },
  listStudentSkills: async () => {
    const { data } = await apiClient.get<StudentSkill[]>("/profile/skills");
    return data;
  },
  upsertStudentSkill: async (payload: {
    skill_name: string;
    self_proficiency: number;
    notes?: string;
  }) => {
    const { data } = await apiClient.post<StudentSkill>("/profile/skills", payload);
    return data;
  },
  deleteStudentSkill: async (skillId: number) => {
    await apiClient.delete(`/profile/skills/${skillId}`);
  },
};

export const rolesApi = {
  listRoles: async (q?: string, domain?: string) => {
    const { data } = await apiClient.get<JobRoleSummary[]>("/roles", {
      params: { q: q || undefined, domain: domain || undefined },
    });
    return data;
  },
  getRoleDetail: async (roleId: number) => {
    const { data } = await apiClient.get<JobRoleDetail>(`/roles/${roleId}`);
    return data;
  },
  analyzeJD: async (payload: { job_description: string; target_role_id?: number }) => {
    const { data } = await apiClient.post<JDAnalysisResponse>("/industry/analyze-jd", payload);
    return data;
  },
};

export const analysisApi = {
  getGapAnalysis: async (roleId: number) => {
    const { data } = await apiClient.get<GapAnalysisResponse>(`/gap-analysis/${roleId}`);
    return data;
  },
  getAssessment: async (skillId: number) => {
    const { data } = await apiClient.get<SkillAssessment>(`/assessments/${skillId}`);
    return data;
  },
  submitAssessment: async (skillId: number, answers: number[]) => {
    const { data } = await apiClient.post<AssessmentSubmitResult>(
      `/assessments/${skillId}/submit`,
      { answers }
    );
    return data;
  },
};

export const roadmapApi = {
  listRoadmaps: async () => {
    const { data } = await apiClient.get<Roadmap[]>("/roadmaps");
    return data;
  },
  generateRoadmap: async (roleId: number) => {
    const { data } = await apiClient.post<Roadmap>(`/roadmaps/generate/${roleId}`);
    return data;
  },
  updateItemStatus: async (itemId: number, status: "pending" | "in_progress" | "completed") => {
    const { data } = await apiClient.patch<Roadmap>(`/roadmaps/items/${itemId}`, { status });
    return data;
  },
};

export const resourcesApi = {
  listResources: async (params?: {
    q?: string;
    difficulty?: string;
    resource_type?: string;
    skill_id?: number;
  }) => {
    const { data } = await apiClient.get<LearningResource[]>("/resources", { params });
    return data;
  },
};
