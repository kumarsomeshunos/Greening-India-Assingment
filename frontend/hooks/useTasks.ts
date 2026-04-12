"use client";

import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Task, TaskStatus } from "@/types";

export function useTasks(projectId: string) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTasks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<{ tasks: Task[] }>(`/projects/${projectId}/tasks`);
      setTasks(data.tasks);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tasks");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  const createTask = useCallback(
    async (payload: Partial<Task>) => {
      const task = await api.post<Task>(`/projects/${projectId}/tasks`, payload);
      setTasks((prev) => [...prev, task]);
      return task;
    },
    [projectId],
  );

  const updateTask = useCallback(async (id: string, payload: Partial<Task>) => {
    const updated = await api.patch<Task>(`/tasks/${id}`, payload);
    setTasks((prev) => prev.map((t) => (t.id === id ? updated : t)));
    return updated;
  }, []);

  // Optimistic status change: update UI immediately, revert if the request fails
  const changeStatus = useCallback(
    async (id: string, newStatus: TaskStatus) => {
      const original = tasks.find((t) => t.id === id);
      if (!original) return;

      // Optimistic update
      setTasks((prev) =>
        prev.map((t) => (t.id === id ? { ...t, status: newStatus } : t)),
      );

      try {
        const updated = await api.patch<Task>(`/tasks/${id}`, { status: newStatus });
        setTasks((prev) => prev.map((t) => (t.id === id ? updated : t)));
      } catch {
        // Revert on failure
        setTasks((prev) =>
          prev.map((t) => (t.id === id ? original : t)),
        );
        toast.error("Failed to update task status");
      }
    },
    [tasks],
  );

  const deleteTask = useCallback(async (id: string) => {
    await api.delete(`/tasks/${id}`);
    setTasks((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return { tasks, loading, error, fetchTasks, createTask, updateTask, changeStatus, deleteTask };
}
