import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import NoteLink from "../components/NoteLink";
import { get, refPath, type NoteRow, type SearchHit, type VaultSummary } from "../lib/api";
import { chip } from "./Domains";

/** 찾기 — the phone's first screen: "내가 적어 둔 그것" in one box (ADR-0019). Reads only. */
export default function Find({ vault }: { vault: VaultSummary }) {
  const [params, setParams] = useSearchParams(); // in the URL: Back from a note returns to the same results
  const q = params.get("q") ?? "";
  const [text, setText] = useState(q);
  const [rows, setRows] = useState<(NoteRow & { snippet?: string })[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    setRows(null); setErr(null); setText(q);
    const url = q ? `/api/search?q=${encodeURIComponent(q)}&limit=30` : "/api/notes?status=verified&limit=15";
    get<SearchHit[] | NoteRow[]>(url).then((r) => { if (alive) setRows(r); }).catch((e: Error) => { if (alive) setErr(e.message); });
    return () => { alive = false; };
  }, [q]);
  return (
    <>
      <h1 className="hub-h1">찾기</h1>
      <form className="hub-find" role="search" onSubmit={(e) => { e.preventDefault(); const t = text.trim(); setParams(t ? { q: t } : {}); }}>
        <input className="mx-input" type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="기억나는 낱말을 적으세요" aria-label="검색어" data-testid="find-input" />
        <button type="submit" className="mx-btn mx-btn-promote">찾기</button>
      </form>
      <h2 className="hub-h2">{q ? `"${q}" 결과 ${rows?.length ?? "…"}` : "최근 검증한 지식"}</h2>
      {err && <div className="mx-badge--blocked" role="alert">{err}</div>}
      {rows?.length === 0 && <p className="mx-muted">찾은 노트가 없습니다. 기밀 노트는 폰에 나오지 않습니다.</p>}
      <div className="hub-stack" data-testid="find-results">
        {rows?.map((n) => (
          <article className="mx-card" key={n.path}>
            <div className="hub-row"><strong><NoteLink vault={vault} path={n.path}>{n.title}</NoteLink></strong><span className={"mx-chip " + chip(n)}>{n.status}</span></div>
            <div className="mx-muted">{n.domains.join(", ")} · {n.created}</div>
            {n.snippet && <div>{n.snippet}</div>}
          </article>
        ))}
      </div>
    </>
  );
}

type NoteDetail = NoteRow & { body: string; backlinks: string[] };

export function NotePage({ vault }: { vault: VaultSummary }) {
  const path = useParams()["*"] ?? "";
  const [note, setNote] = useState<NoteDetail | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    setNote(null); setErr(null);
    get<NoteDetail>(`/api/notes/${refPath(path)}`).then((n) => { if (alive) setNote(n); }).catch((e: Error) => { if (alive) setErr(e.message); });
    return () => { alive = false; };
  }, [path]);
  if (err) return <div className="mx-badge--blocked" role="alert">{err}</div>;
  if (!note) return <p className="mx-muted">loading…</p>;
  return (
    <>
      <h1 className="hub-h1">{note.title}</h1>
      <div className="hub-row hub-sub"><span className={"mx-chip " + chip(note)}>{note.status}</span><span>{note.type} · {note.domains.join(", ")} · 작성 {note.created}{note.reviewed ? ` · 검토 ${note.reviewed}` : ""}</span></div>
      {note.status !== "verified" && <p><span className="mx-chip mx-chip--unverified">아직 사람이 검증하지 않은 글입니다</span></p>}
      <article className="mx-card hub-note" data-testid="note-body">{note.body}</article>
      {note.backlinks.length > 0 && (
        <>
          <h2 className="hub-h2">이 노트를 가리키는 노트</h2>
          <ul>{note.backlinks.map((b) => <li key={b}><NoteLink vault={vault} path={b}>{b.split("/").pop()?.replace(/\.md$/, "")}</NoteLink></li>)}</ul>
        </>
      )}
    </>
  );
}
