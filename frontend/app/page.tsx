import Link from "next/link";

export default function Home() {
  return <main className="landing">
    <header className="landing-header"><Link className="brand" href="/">ResearchIQ<span>.</span></Link><Link href="/login">Sign in</Link></header>
    <section className="hero">
      <div>
        <h1>Find the evidence.<br />Follow the source.</h1>
        <p>Build a private library of scientific papers, search across their full text, and trace each answer back to the page that supports it.</p>
        <Link className="button" href="/dashboard">Open your workspace</Link>
      </div>
      <div className="hero-index">
        <div><h2>Library</h2><p>Upload PDFs and organize your reading.</p></div>
        <div><h2>Discovery</h2><p>Find relevant passages across papers.</p></div>
        <div><h2>Evidence</h2><p>Review page-level sources before you cite.</p></div>
      </div>
    </section>
  </main>;
}
