"use client";

import Link from "next/link";
import { Trash2 } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { Project } from "@/types";

interface Props {
  project: Project;
  onDelete: (id: string) => void;
}

export function ProjectCard({ project, onDelete }: Props) {
  const created = new Date(project.created_at).toLocaleDateString();

  return (
    <Card className="flex flex-col justify-between hover:shadow-md transition-shadow">
      <CardHeader>
        <Link href={`/projects/${project.id}`}>
          <CardTitle className="hover:underline cursor-pointer">{project.name}</CardTitle>
        </Link>
        {project.description && (
          <CardDescription className="line-clamp-2">{project.description}</CardDescription>
        )}
        {!project.description && (
          <CardDescription className="text-muted-foreground/50 italic">No description</CardDescription>
        )}
      </CardHeader>
      <CardFooter className="flex items-center justify-between text-xs text-muted-foreground">
        <span>Created {created}</span>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 text-muted-foreground hover:text-red-500"
          onClick={() => onDelete(project.id)}
          aria-label="Delete project"
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      </CardFooter>
    </Card>
  );
}
