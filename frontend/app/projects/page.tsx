"use client";

import { useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { useProjects } from "@/hooks/useProjects";
import { ProjectCard } from "@/components/projects/ProjectCard";
import { CreateProjectDialog } from "@/components/projects/CreateProjectDialog";
import { Button } from "@/components/ui/button";

export default function ProjectsPage() {
  const { projects, loading, error, fetchProjects, createProject, deleteProject } = useProjects();
  const [dialogOpen, setDialogOpen] = useState(false);

  async function handleCreate(name: string, description?: string) {
    try {
      await createProject(name, description);
      toast.success("Project created");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not create project");
      throw err; // let the dialog stay open
    }
  }

  async function handleDelete(id: string) {
    if (!confirm("Delete this project and all its tasks?")) return;
    try {
      await deleteProject(id);
      toast.success("Project deleted");
    } catch {
      toast.error("Could not delete project");
    }
  }

  return (
    <div className="flex-1 p-6 max-w-5xl mx-auto w-full">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Projects</h1>
        <Button onClick={() => setDialogOpen(true)}>
          <Plus className="mr-2 h-4 w-4" />
          New project
        </Button>
      </div>

      {loading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 rounded-lg bg-muted animate-pulse" />
          ))}
        </div>
      )}

      {!loading && error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
          <button onClick={fetchProjects} className="ml-2 underline">
            Retry
          </button>
        </div>
      )}

      {!loading && !error && projects.length === 0 && (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <p className="text-muted-foreground">You don&apos;t have any projects yet.</p>
          <Button className="mt-4" onClick={() => setDialogOpen(true)}>
            Create your first project
          </Button>
        </div>
      )}

      {!loading && !error && projects.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((project) => (
            <ProjectCard key={project.id} project={project} onDelete={handleDelete} />
          ))}
        </div>
      )}

      <CreateProjectDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onCreate={handleCreate}
      />
    </div>
  );
}
