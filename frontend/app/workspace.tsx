"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Button } from "../components/ui/button";

type Paper = {
  id: string; filename: string; title: string | null; authors: string[];
  abstract: string | null; year: number | null; doi: string | null;
  status: "queued" | "processing" | "ready" | "failed"; error: string | null; page_count: number | null;
};
type Source = { chunk_id: string; document_id: string; title: string; page: number; quote: string };
type Passage = Omit<Source, "quote"> & { content: string; score: number };
type Answer = { status: string; message: string; sources: Source[] };
type Listing = { items: Paper[]; next_offset: number | null };
type Account = { email: string };

class APIError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, { ...options, cache: "no-store" });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const explanation = payload?.detail;
    throw new APIError(typeof explanation === "string" ? explanation :
      Array.isArray(explanation) ? "Check the submitted fields and try again." :
      "The request failed. Please try again.", response.status);
  }
  return response.status === 204 ? undefined as T : response.json();
}

function post<T>(path: string, data: object) {
  return api<T>(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
}

function failure(error: unknown) { return error instanceof Error ? error.message : "The request failed."; }

function Feedback({ error, busy }: { error?: string; busy?: boolean }) {
  return <>{error && <p role="alert" className="error">{error}</p>}{busy && <p role="status">Working…</p>}</>;
}

function useData<T>(path: string, interval = 0) {
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>({ path: "" });
  const [revision, setRevision] = useState(0);
  const reload = useCallback(() => setRevision(value => value + 1), []);
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await api<T>(path);
        if (active) setResult({ path, data });
      } catch (error) {
        if (active) setResult(previous => ({ path, data: previous.path === path ? previous.data : undefined, error: failure(error) }));
      }
    }
    void load();
    const timer = interval ? setInterval(load, interval) : null;
    return () => { active = false; if (timer) clearInterval(timer); };
  }, [path, interval, revision]);
  const current = result.path === path ? result : undefined;
  return { data: current?.data, error: current?.error, busy: !current, reload };
}

const labels: Record<string, string> = {
  dashboard: "Overview", library: "Library", upload: "Upload", search: "Semantic search",
  assistant: "Research assistant", comparison: "Compare papers", citations: "Citations",
  settings: "Settings", paper: "Paper detail",
};

function Login() {
  const router = useRouter();
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError(""); setBusy(true);
    try {
      await post(register ? "/auth/register" : "/auth/login", { email: form.get("email"), password: form.get("password") });
      router.replace("/dashboard");
    } catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  return <main className="login"><Link className="brand" href="/">ResearchIQ<span>.</span></Link>
    <section className="panel"><h1>{register ? "Create an account" : "Sign in"}</h1>
      <form onSubmit={submit}>
        <label>Email<input autoComplete="email" name="email" type="email" required /></label>
        <label>Password<input autoComplete={register ? "new-password" : "current-password"} name="password" type="password" minLength={12} maxLength={128} required /></label>
        <Button disabled={busy}>{register ? "Create account" : "Sign in"}</Button>
      </form>
      <Feedback error={error} busy={busy} />
      <Button type="button" className="secondary" onClick={() => { setRegister(!register); setError(""); }}>{register ? "Use an existing account" : "Create an account"}</Button>
    </section>
  </main>;
}

export function Workspace({ view, paperId }: { view: string; paperId?: string }) {
  return view === "login" ? <Login /> : <Authenticated view={view} paperId={paperId} />;
}

function Authenticated({ view, paperId }: { view: string; paperId?: string }) {
  const router = useRouter();
  const [account, setAccount] = useState<Account>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api<Account>("/auth/me").then(value => { if (active) setAccount(value); })
      .catch(error => {
        if (!active) return;
        if (error instanceof APIError && error.status === 401) router.replace("/login");
        else setError(failure(error));
      });
    return () => { active = false; };
  }, [router]);
  if (!account) return <main className="login"><Feedback error={error} busy={!error} /></main>;
  const views: Record<string, ReactNode> = {
    dashboard: <Dashboard />, library: <Library />, upload: <Upload />, search: <Discovery mode="search" />,
    assistant: <Discovery mode="assistant" />, comparison: <Comparison />, citations: <Citations />,
    settings: <Settings account={account} />, paper: paperId && <Detail key={paperId} id={paperId} />,
  };
  return <div className="shell">
    <aside><Link className="brand" href="/">ResearchIQ<span>.</span></Link>
      <nav aria-label="Workspace">{Object.entries(labels).filter(([key]) => key !== "paper").map(([key, label]) =>
        <Link key={key} href={`/${key}`} aria-current={key === view || (key === "library" && view === "paper") ? "page" : undefined}>{label}</Link>)}</nav>
    </aside>
    <main className="workspace"><header className="heading"><h1>{labels[view]}</h1></header>{views[view]}</main>
  </div>;
}

function Dashboard() {
  const result = useData<{ counts: Record<string, number>; topics: { term: string; papers: number }[]; analyzed_papers: number }>("/dashboard", 5000);
  if (!result.data) return <Feedback {...result} />;
  const { counts, topics, analyzed_papers } = result.data;
  const cards = [
    ["Total papers", Object.values(counts).reduce((a, b) => a + b, 0)], ["Ready", counts.ready ?? 0],
    ["In progress", (counts.queued ?? 0) + (counts.processing ?? 0)], ["Failed", counts.failed ?? 0],
  ];
  return <><Feedback {...result} /><div className="stats">{cards.map(([label, value]) => <div className="panel" key={label}><p>{label}</p><strong>{value}</strong></div>)}</div>
    <section className="panel"><h2>Recurring keywords</h2>
      {topics.length ? <><p>Titles and abstracts from {analyzed_papers} recently processed papers.</p>
        <ul className="topics">{topics.map(({ term, papers }) => <li key={term}><span>{term}</span><meter min={0} max={analyzed_papers} value={papers} aria-label={`${term} in ${papers} papers`} /><span>{papers}</span></li>)}</ul></> :
        <p>Keywords appear here after a paper has been processed.</p>}
    </section><Link className="button" href="/upload">Upload a PDF</Link></>;
}

function Status({ paper }: { paper: Paper }) { return <span className={`status ${paper.status}`}>{paper.status}</span>; }

function Library() {
  const [offset, setOffset] = useState(0);
  const result = useData<Listing>(`/documents?offset=${offset}`, 4000);
  return <><Link className="button" href="/upload">Upload a PDF</Link><Feedback {...result} />
    {result.data && <section className="panel">
      {result.data.items.length ? <ul className="rows">{result.data.items.map(paper =>
        <li key={paper.id}><Link href={`/library/${paper.id}`}>{paper.title || paper.filename}</Link><Status paper={paper} /></li>)}</ul> :
        <p>{offset ? "No papers on this page." : "Your library is empty."}</p>}
      <div className="actions">
        {offset > 0 && <Button className="secondary" onClick={() => setOffset(Math.max(0, offset - 25))}>Previous</Button>}
        {result.data.next_offset !== null && <Button className="secondary" onClick={() => setOffset(result.data?.next_offset ?? 0)}>Next</Button>}
      </div>
    </section>}</>;
}

function Upload() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    const file = body.get("file");
    if (!(file instanceof File) || !file.size || file.size > 20 * 1024 * 1024) {
      setError("Choose a PDF of 20 MiB or smaller."); return;
    }
    setError(""); setBusy(true);
    try {
      const paper = await api<Paper>("/documents", { method: "POST", body });
      router.push(`/library/${paper.id}`);
    } catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  return <section className="panel"><p>Text-based PDFs up to 20 MiB and 200 pages. Processing continues after you leave this page.</p>
    <form onSubmit={submit}><label>PDF file<input name="file" type="file" accept=".pdf,application/pdf" required /></label>
      <Button disabled={busy}>Upload PDF</Button></form><Feedback error={error} busy={busy} /></section>;
}

function Evidence({ answer }: { answer: Answer }) {
  return <div><p>{answer.message}</p><div className="evidence">{answer.sources.map(source =>
    <figure key={`${source.chunk_id}-${source.quote}`}><blockquote>{source.quote}</blockquote>
      <figcaption><Link href={`/library/${source.document_id}`}>{source.title}</Link> · p. {source.page}</figcaption></figure>)}</div></div>;
}

function Detail({ id }: { id: string }) {
  const router = useRouter();
  const result = useData<Paper>(`/documents/${id}`, 3500);
  const [analysis, setAnalysis] = useState<Record<string, Answer>>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function action(name: "analysis" | "delete" | "retry") {
    if (name === "delete" && !window.confirm("Delete this paper and its extracted passages?")) return;
    setError(""); setBusy(true);
    try {
      if (name === "analysis") {
        const data = await api<{ sections: Record<string, Answer> }>(`/documents/${id}/analysis`, { method: "POST" });
        setAnalysis(data.sections);
      } else if (name === "delete") {
        await api(`/documents/${id}`, { method: "DELETE" });
        router.push("/library");
      } else {
        await api(`/documents/${id}/retry`, { method: "POST" });
        result.reload();
      }
    } catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  const paper = result.data;
  if (!paper) return <Feedback {...result} />;
  return <><section className="panel"><Status paper={paper} /><h2 className="paper-title">{paper.title || paper.filename}</h2>
    <PaperFacts paper={paper} />
    {paper.error && <p role="alert" className="error">{paper.error}</p>}
    <div className="actions">
      {paper.status === "ready" && <Button disabled={busy} onClick={() => void action("analysis")}>Analyze paper</Button>}
      {paper.status === "failed" && <Button disabled={busy} onClick={() => void action("retry")}>Retry processing</Button>}
      <a className="button secondary" href={`/api/documents/${id}/file`}>Download PDF</a>
      <Button className="secondary" disabled={busy} onClick={() => void action("delete")}>Delete paper</Button>
    </div><Feedback error={error || result.error} busy={busy} /></section>
    {analysis && Object.entries(analysis).map(([name, answer]) => <section className="panel" key={name}><h2>{name}</h2><Evidence answer={answer} /></section>)}
  </>;
}

function PaperFacts({ paper }: { paper: Paper }) {
  return <dl className="facts">
    {paper.authors.length > 0 && <><dt>Authors</dt><dd>{paper.authors.join(", ")}</dd></>}
    {paper.year && <><dt>Year</dt><dd>{paper.year}</dd></>}
    {paper.doi && <><dt>DOI</dt><dd>{paper.doi}</dd></>}
    {paper.page_count && <><dt>Pages</dt><dd>{paper.page_count}</dd></>}
    <dt>Abstract</dt><dd>{paper.abstract || "No abstract extracted."}</dd>
  </dl>;
}

function Discovery({ mode }: { mode: "search" | "assistant" }) {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState<Answer>();
  const [passages, setPassages] = useState<Passage[]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [lastSearch, setLastSearch] = useState(0);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(""); setBusy(true); setAnswer(undefined); setPassages(undefined);
    try {
      if (mode === "assistant") setAnswer(await post<Answer>("/assistant", { query }));
      else {
        setPassages((await post<{ results: Passage[] }>("/search", { query })).results);
        setLastSearch(value => value + 1);
      }
    } catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  return <><section className="panel"><form onSubmit={submit}>
    <label>{mode === "assistant" ? "Ask a question about your papers" : "Search your processed papers"}
      <textarea required minLength={2} maxLength={500} value={query} onChange={event => setQuery(event.target.value)} rows={3} /></label>
    <Button disabled={busy}>{mode === "assistant" ? "Find evidence" : "Search papers"}</Button>
  </form><Feedback error={error} busy={busy} /></section>
    {answer && <section className="panel"><Evidence answer={answer} /></section>}
    {passages && <section className="panel"><h2>Ranked passages</h2>
      {passages.length ? <div className="evidence">{passages.map(passage => <figure key={passage.chunk_id}>
        <figcaption><Link href={`/library/${passage.document_id}`}>{passage.title}</Link> · p. {passage.page}</figcaption>
        <blockquote>{passage.content}</blockquote></figure>)}</div> : <p>No matching passages were found.</p>}
    </section>}
    {mode === "search" && <History key={lastSearch} setQuery={setQuery} />}
  </>;
}

function History({ setQuery }: { setQuery: (query: string) => void }) {
  const [before, setBefore] = useState<number | null>(null);
  const result = useData<{ items: { id: number; query: string; created_at: string }[]; next_before: number | null }>(
    before ? `/history?before=${before}` : "/history");
  return <section className="panel"><h2>Search history</h2><Feedback {...result} />
    {result.data && (result.data.items.length ? <ul className="rows">{result.data.items.map(item =>
      <li key={item.id}><Button className="secondary" onClick={() => setQuery(item.query)}>{item.query}</Button>
        <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleDateString()}</time></li>)}</ul> :
      <p>No searches recorded.</p>)}
    <div className="actions">
      {before && <Button className="secondary" onClick={() => setBefore(null)}>Latest searches</Button>}
      {result.data?.next_before && <Button className="secondary" onClick={() => setBefore(result.data?.next_before ?? null)}>Older searches</Button>}
    </div></section>;
}

function PaperPicker({ selected, onPick, multiple = false }: { selected: string[]; onPick: (id: string) => void; multiple?: boolean }) {
  const [offset, setOffset] = useState(0);
  const result = useData<Listing>(`/documents?offset=${offset}`);
  return <fieldset><legend>{multiple ? "Choose two to four papers" : "Choose a paper"}</legend><Feedback {...result} />
    {result.data?.items.map(paper => <label className="choice" key={paper.id}><input type={multiple ? "checkbox" : "radio"} name="papers"
      checked={selected.includes(paper.id)} disabled={multiple && selected.length === 4 && !selected.includes(paper.id)}
      onChange={() => onPick(paper.id)} />{paper.title || paper.filename}</label>)}
    {result.data?.items.length === 0 && <p>No papers on this page.</p>}
    <div className="actions">
      {offset > 0 && <Button type="button" className="secondary" onClick={() => setOffset(offset - 25)}>Previous</Button>}
      {result.data?.next_offset && <Button type="button" className="secondary" onClick={() => setOffset(result.data?.next_offset ?? 0)}>Next</Button>}
    </div></fieldset>;
}

function Comparison() {
  const [ids, setIds] = useState<string[]>([]);
  const [papers, setPapers] = useState<Paper[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function compare() {
    setError(""); setBusy(true); setPapers([]);
    try { setPapers((await post<{ papers: Paper[] }>("/comparison", { document_ids: ids })).papers); }
    catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  return <><section className="panel">
    <PaperPicker selected={ids} multiple onPick={id => setIds(ids.includes(id) ? ids.filter(value => id !== value) : [...ids, id])} />
    <Button disabled={ids.length < 2 || busy} onClick={() => void compare()}>Compare {ids.length || ""} papers</Button>
    <Feedback error={error} busy={busy} /></section>
    <div className="comparison">{papers.map(paper => <article className="panel" key={paper.id}><Status paper={paper} />
      <h2><Link href={`/library/${paper.id}`}>{paper.title || paper.filename}</Link></h2><PaperFacts paper={paper} /></article>)}</div></>;
}

function Citations() {
  const [id, setId] = useState("");
  return <><section className="panel"><PaperPicker selected={id ? [id] : []} onPick={setId} /></section>
    {id && <CitationOutput key={id} id={id} />}</>;
}

function CitationOutput({ id }: { id: string }) {
  const result = useData<{ citations: Record<string, string> }>(`/documents/${id}/citations`);
  const [copied, setCopied] = useState("");
  const [error, setError] = useState("");
  return <section className="panel"><Feedback error={error || result.error} busy={result.busy} />
    <p>Unavailable bibliographic fields are omitted. Review the metadata before submitting a bibliography.</p>
    {result.data && Object.entries(result.data.citations).map(([style, citation]) => <div className="citation" key={style}>
      <h2>{style}</h2><p>{citation || "No bibliographic metadata available."}</p>
      {citation && <div className="actions"><Button className="secondary" onClick={() => {
        setError("");
        void navigator.clipboard.writeText(citation).then(() => setCopied(style)).catch(() => setError("Clipboard access failed."));
      }}>Copy {style}</Button>
        <a download={`citation-${style.toLowerCase()}.txt`} href={`data:text/plain;charset=utf-8,${encodeURIComponent(citation)}`}>Download</a></div>}
    </div>)}
    {copied && <p role="status">{copied} citation copied.</p>}
  </section>;
}

function Settings({ account }: { account: Account }) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function logout() {
    setBusy(true); setError("");
    try { await api("/auth/logout", { method: "POST" }); router.replace("/login"); }
    catch (error) { setError(failure(error)); setBusy(false); }
  }
  return <section className="panel"><h2>Account</h2><p>{account.email}</p>
    <Button disabled={busy} onClick={() => void logout()}>Sign out</Button><Feedback error={error} busy={busy} /></section>;
}
