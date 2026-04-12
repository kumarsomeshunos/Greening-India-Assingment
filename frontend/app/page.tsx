import { redirect } from "next/navigation";
import { cookies } from "next/headers";

// Root route: send authenticated users to their projects, others to login.
export default async function Home() {
  const cookieStore = await cookies();
  const token = cookieStore.get("taskflow_token");

  if (token?.value) {
    redirect("/projects");
  } else {
    redirect("/login");
  }
}
