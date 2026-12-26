import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { get, userPost, type ObsidianStatus, type Stats, type VaultSummary } from "../lib/api";

const LABEL: Record<string, string> = {
  inbox_dwell_days: "Inbox 체류 (일)", verified_per_week: "주간 verified", ai_promotion_rate: "AI 초안 승격률",
  orphan_ratio: "고아 노트 비율", cross_domain_ratio: "Cross-domain 비율", outputs_per_month: "월간 산출물",
  reuse_ratio: "재사용 비율 (verified 중 강도 ≥ 2)", reuse_lag_days: "재사용 지연 (일, 중앙값)", compose_sources_avg: "산출물당 verified 출처",
};
/** ADR-0012 myelin strength rows: text label + meaning, never colour alone. */
const STRENGTH: { level: "1" | "2" | "3"; label: string; meaning: string }[] = [
  { level: "1", label: "myelin ×1", meaning: "verified — 검증만 됨" },
  { level: "2", label: "myelin ×2", meaning: "reused — 링크 2+ 또는 산출물에 인용" },
  { level: "3", label: "myelin ×3", meaning: "hub — Commons 인용 또는 링크 5+ · 산출물 2+" },
];

/** verified notes with strength ≥ 2 (reused), from the strength histogram. */
function reused(stats: Stats | null): number {
  const h = stats?.by_strength ?? {};
  return (h["2"] ?? 0) + (h["3"] ?? 0);
}

export default function Dashboard({ vault }: { vault: VaultSummary }) {
  const [stats, setStats] = useState<Stats | null>(null);
  const [log, setLog] = useState<{ hash: string; date: string; subject: string }[]>([]);
  const [obs, setObs] = useState<ObsidianStatus | null>(null);
  const [obsMsg, setObsMsg] = useState<string | null>(null);
  const phone = vault.mode === "phone"; // no git log and no Obsidian there
  useEffect(() => {
    void get<Stats>("/api/stats").then(setStats);
    if (phone) return;
    void get<{ hash: string; date: string; subject: string }[]>("/api/git/log?limit=8").then(setLog);
    void get<ObsidianStatus>("/api/obsidian").then(setObs).catch(() => setObs(null));
  }, [phone]);
  /** Only from the button's onClick (ADR-0009): writes .obsidian/*.json and commits. */
  const setupObsidian = () => {
    setObsMsg(null);
    userPost<{ touched: string[]; commit: string | null; status: ObsidianStatus }>("/api/obsidian/setup")
      .then((r) => { setObs(r.status); setObsMsg(r.touched.length ? `설정 ${r.touched.length}개 기록 · commit ${r.commit?.slice(0, 7) ?? "-"}` : "이미 준비됨 — 변경 없음"); })
      .catch((e: Error) => setObsMsg(e.message));
  };
  return (
    <>
      <h1 className="hub-h1">Dashboard</h1>
      <p className="hub-sub">{vault.owner?.name} 의 지식 신경망 · {stats?.notes ?? "…"} notes · as of {stats?.as_of ?? "…"}</p>
      <div className="hub-grid" data-testid="kpi-grid">
        <article className="mx-card mx-kpi"><div className="mx-kpi__value mx-kpi__value--verified" data-testid="kpi-verified">{stats?.by_status.verified ?? 0}</div><div className="mx-kpi__label">verified · myelinated</div></article>
        <article className="mx-card mx-kpi"><div className="mx-kpi__value mx-kpi__value--ai" data-testid="kpi-queue">{stats?.review_queue ?? 0}</div><div className="mx-kpi__label">Review Gate 대기 <Link to="/review">→</Link></div></article>
        <article className="mx-card mx-kpi"><div className="mx-kpi__value mx-kpi__value--blocked">{stats?.guard_blocks_7d ?? 0}</div><div className="mx-kpi__label">Guard 차단 (7일)</div></article>
        <article className="mx-card mx-kpi"><div className="mx-kpi__value">{stats?.parse_errors ?? 0}</div><div className="mx-kpi__label">doctor 파싱 오류</div></article>
      </div>
      <h2 className="hub-h2">Myelination (ADR-0012) <span className="mx-muted" style={{ fontWeight: 400, fontSize: "var(--mx-font-size-sm)" }}>— 쓸수록 빨라지는 지식 신경망: 검증되고 재사용될수록 강도가 오른다</span></h2>
      <div className="hub-grid" data-testid="myelination">
        <article className="mx-card mx-kpi mx-ring--verified">
          <div className="mx-kpi__value mx-kpi__value--verified" data-testid="kpi-reused-pct">{stats?.reuse_ratio == null ? "-" : `${Math.round(stats.reuse_ratio * 100)}%`}</div>
          <div className="mx-kpi__label">verified 중 재사용됨 (강도 ≥ 2) · {reused(stats)} / {stats?.by_status.verified ?? 0}</div>
        </article>
        <article className="mx-card hub-card--table" style={{ padding: 0 }}>
          <table className="mx-table" data-testid="strength-table">
            <thead><tr><th>강도</th><th>노트</th><th>의미</th></tr></thead>
            <tbody>
              {STRENGTH.map((s) => (
                <tr key={s.level}><td><span className={"mx-chip " + (s.level === "1" ? "mx-chip--unverified" : "mx-chip--verified")}>{s.label}</span></td><td className="mx-mono" data-testid={`strength-count-${s.level}`}>{stats?.by_strength?.[s.level] ?? 0}</td><td className="mx-muted">{s.meaning}</td></tr>
              ))}
            </tbody>
          </table>
        </article>
      </div>
      <h2 className="hub-h2">지표 (정본 §11.1 · ADR-0012)</h2>
      <div className="mx-card hub-card--table" style={{ padding: 0 }}>
        <table className="mx-table">
          <thead><tr><th>KPI</th><th>값</th><th>목표</th></tr></thead>
          <tbody>
            {stats?.kpi.map((k) => (
              <tr key={k.kpi}><td>{LABEL[k.kpi] ?? k.kpi} <span className="mx-muted mx-mono">{k.kpi}</span></td><td className="mx-mono">{k.value ?? "-"}</td><td>{k.target} {k.status === "alert" && <span className="mx-badge--blocked" data-testid={`kpi-alert-${k.kpi}`}>목표 이탈</span>}{k.status === "ok" && <span className="mx-chip mx-chip--verified">달성</span>}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      {!phone && <><h2 className="hub-h2">Obsidian Graph View <span className="mx-muted" style={{ fontWeight: 400, fontSize: "var(--mx-font-size-sm)" }}>— 같은 Vault, 같은 색: Domain 폴더가 Emboss accent 로 묶인다</span></h2>
      <div className="mx-card hub-stack" data-testid="obsidian-card">
        {obs === null && <span className="mx-muted">Obsidian 상태를 읽는 중…</span>}
        {obs && (
          <>
            <div className="hub-row">
              <span className={"mx-chip " + (obs.graph_enabled ? "mx-chip--verified" : "mx-chip--unverified")} data-testid="obsidian-graph">{obs.graph_enabled ? "Graph View on" : "Graph View off"}</span>
              <span className={"mx-chip " + (obs.domains_without_group.length === 0 ? "mx-chip--verified" : "mx-chip--unverified")}>색 그룹 {obs.color_groups}{obs.domains_without_group.length > 0 && ` · 없음: ${obs.domains_without_group.join(", ")}`}</span>
              <span className="mx-chip">{obs.theme ?? "테마 미설정"}</span>
              <span className={"mx-chip " + (obs.registered === false ? "mx-chip--unverified" : "")} data-testid="obsidian-registered">{obs.registered === true ? "Obsidian 에 등록됨" : obs.registered === false ? "Obsidian 미등록" : "등록 여부 확인 불가"}</span>
            </div>
            <div className="hub-row">
              <a className="mx-btn mx-btn-promote" href={obs.graph_url} data-testid="obsidian-graph-link" title={obs.advanced_uri ? "Advanced URI 로 Graph View 를 바로 연다" : "Vault 를 연 뒤 Ctrl/Cmd+G 가 Graph View"}>{obs.advanced_uri ? "Graph View 열기" : "Obsidian 에서 Vault 열기 (Graph View: Ctrl+G)"}</a>
              {!obs.ready && <button type="button" className="mx-btn" onClick={setupObsidian} data-testid="obsidian-setup">Graph View 설정 쓰기</button>}
              <span className="mx-muted mx-mono">{obs.root}</span>
            </div>
            {obs.registered === false && <span className="mx-muted">처음 한 번은 위 링크로 Vault 를 열어야 Obsidian 이 이 Vault 를 기억한다 (`obsidian://open?path=`).</span>}
            {obs.error && <span className="mx-badge--blocked">{obs.error}</span>}
            {obsMsg && <span className="mx-muted" data-testid="obsidian-msg">{obsMsg}</span>}
          </>
        )}
      </div>
      <h2 className="hub-h2">최근 커밋</h2>
      <div className="mx-card hub-stack" data-testid="git-log">
        {log.length === 0 && <span className="mx-muted">아직 커밋이 없습니다.</span>}
        {log.map((c) => (<div key={c.hash} className="hub-row"><span className="mx-mono mx-muted">{c.hash.slice(0, 7)}</span><span>{c.subject}</span></div>))}
      </div></>}
    </>
  );
}
