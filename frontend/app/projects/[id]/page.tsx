"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { TaskList } from "@/components/tasks/TaskList";
import { Button } from "@/components/ui/button";
import type { ProjectWithTasks, User } from "@/types";

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [project, setProject] = useState<ProjectWithTasks | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [members, setMembers] = useState<User[]>([]);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await api.get<ProjectWithTasks>(`/projects/${id}`);
        setProject(data);

        // Build a unique list of members: owner + assignees
        const seen = new Set<string>();
        const userIds: string[] = [];

        if (!seen.has(data.owner_id)) {
          seen.add(data.owner_id);
          userIds.push(data.owner_id);
        }

        for (const task of data.tasks) {
          if (task.assignee_id && !seen.has(task.assignee_id)) {
            seen.add(task.assignee_id);
            userIds.push(task.assignee_id);
          }
        }

        // We don't have a /users endpoint, so we use what we have from tasks
        // plus the current user from localStorage
        const storedUser = localStorage.getItem("taskflow_user");
        const currentUser: User | null = storedUser ? JSON.parse(storedUser) : null;

        const memberList: User[] = [];
        if (currentUser) memberList.push(currentUser);
        setMembers(memberList);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load project");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [id]);

  if (loading) {
    return (
      <div className="flex-1 p-6 max-w-5xl mx-auto w-full">
        <div className="h-8 w-48 bg-muted rounded animate-pulse mb-2" />
        <div className="h-4 w-72 bg-muted rounded animate-pulse mb-8" />
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 rounded-lg bg-muted animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex-1 p-6 max-w-5xl mx-auto w-full">
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      </div>
    );
  }

  if (!project) return null;

  return (
    <div className="flex-1 p-6 max-w-5xl mx-auto w-full">
      <Button
        variant="ghost"
        size="sm"
        className="mb-4 -ml-2 text-muted-foreground"
        onClick={() => router.push("/projects")}
      >
        <ArrowLeft className="mr-1 h-4 w-4" />
        Back to projects
      </Button>

      <div className="mb-6">
        <h1 className="text-2xl font-bold">{project.name}</h1>
        {project.description && (
          <p className="mt-1 text-muted-foreground">{project.description}</p>
        )}
      </div>

      <TaskList projectId={id} projectMembers={members} />
    </div>
  );
}
