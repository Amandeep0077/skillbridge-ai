import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Clock, ExternalLink, Search } from "lucide-react";
import { resourcesApi } from "@/lib/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export function ResourcesPage() {
  const [q, setQ] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [resourceType, setResourceType] = useState("");

  const { data: resources = [], isLoading } = useQuery({
    queryKey: ["resources", q, difficulty, resourceType],
    queryFn: () =>
      resourcesApi.listResources({
        q: q || undefined,
        difficulty: difficulty || undefined,
        resource_type: resourceType || undefined,
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Free Learning Resource Hub</h1>
        <p className="text-sm text-slate-500">
          Curated 100% free documentation, courses, and interactive labs from MDN, freeCodeCamp,
          CS50, MIT OpenCourseWare, NPTEL, Hugging Face Learn, and official docs.
        </p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-5 flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
            <Input
              className="pl-9"
              placeholder="Search by skill, platform, or title..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <select
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
          >
            <option value="">All Difficulty Levels</option>
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </select>
          <select
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            value={resourceType}
            onChange={(e) => setResourceType(e.target.value)}
          >
            <option value="">All Resource Types</option>
            <option value="Course">Course</option>
            <option value="Documentation">Documentation</option>
            <option value="Interactive">Interactive</option>
            <option value="Tutorial">Tutorial</option>
            <option value="GitHub Repo">GitHub Repo</option>
          </select>
        </CardContent>
      </Card>

      {isLoading && <p className="text-sm text-slate-500">Loading free resources...</p>}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {resources.map((res) => (
          <Card key={res.id} className="flex flex-col justify-between hover:border-blue-300 transition-colors">
            <CardHeader>
              <div className="flex items-center justify-between gap-2 mb-1">
                <Badge variant="info">{res.skill_name}</Badge>
                <Badge variant="success">Free</Badge>
              </div>
              <CardTitle className="text-base leading-snug">{res.title}</CardTitle>
              <CardDescription className="text-xs font-medium text-slate-600">
                {res.platform}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-xs text-slate-600 leading-relaxed">{res.description}</p>
              <div className="flex items-center justify-between pt-2 border-t border-slate-100">
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <Badge variant="outline">{res.difficulty}</Badge>
                  <Badge variant="outline">{res.resource_type}</Badge>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3 w-3" /> {res.estimated_hours}h
                  </span>
                </div>
                <a
                  href={res.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
                >
                  Open <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
