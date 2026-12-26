import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { obsidianOpen, refPath, type VaultSummary } from "../lib/api";

/** On this PC a note opens in Obsidian. On a channel (no Vault path is served) it opens in the Hub itself. */
export default function NoteLink({ vault, path, children, ...rest }: { vault: VaultSummary; path: string; children: ReactNode; className?: string; title?: string }) {
  if (!vault.root) return <Link to={`/note/${refPath(path)}`} {...rest} data-testid="note-link">{children}</Link>;
  return <a href={obsidianOpen(`${vault.root}/${path}`)} {...rest}>{children}</a>;
}
