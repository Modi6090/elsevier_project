import { notFound } from "next/navigation";
import { Workspace } from "../workspace";

const pages = ["login", "dashboard", "library", "upload", "search", "assistant", "comparison", "citations", "settings"];

export default async function Section({ params }: { params: Promise<{ section: string[] }> }) {
  const { section } = await params;
  const [view, paper] = section;
  if (section.length === 1 && pages.includes(view)) return <Workspace view={view} />;
  if (section.length === 2 && view === "library" && /^[0-9a-f-]{36}$/i.test(paper)) {
    return <Workspace view="paper" paperId={paper} />;
  }
  notFound();
}
