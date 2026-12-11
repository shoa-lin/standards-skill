#!/usr/bin/env python3
"""对照 RFC Editor rfc-index 与本地快照，标出需人工复核的卡片。

不改写卡片中「人工判断」正文。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

NS = "https://www.rfc-editor.org/rfc-index"
REL_KEYS = ("obsoletes", "obsoleted-by", "updates", "updated-by")


def q(tag: str) -> str:
    return f"{{{NS}}}{tag}"


def parse_index_xml(path: Path) -> dict[str, dict[str, Any]]:
    root = ET.parse(path).getroot()
    entries: dict[str, dict[str, Any]] = {}

    def rel(el: ET.Element, tag: str) -> list[str]:
        parent = el.find(q(tag))
        if parent is None:
            return []
        return [c.text for c in parent.findall(q("doc-id")) if c.text]

    for el in root.findall(q("rfc-entry")):
        doc = el.find(q("doc-id"))
        if doc is None or not doc.text:
            continue
        title_el = el.find(q("title"))
        status_el = el.find(q("current-status"))
        also = el.find(q("is-also"))
        is_also = []
        if also is not None:
            is_also = [c.text for c in also.findall(q("doc-id")) if c.text]
        entries[doc.text] = {
            "title": title_el.text if title_el is not None else "",
            "current-status": status_el.text if status_el is not None else "",
            "is-also": is_also,
            "obsoletes": rel(el, "obsoletes"),
            "obsoleted-by": rel(el, "obsoleted-by"),
            "updates": rel(el, "updates"),
            "updated-by": rel(el, "updated-by"),
        }
    return entries


def download_index(url: str, dest: Path) -> Path:
    """下载官方索引到 dest；校验能解析且含 rfc-entry，失败时不覆盖已有文件。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "standards-skill-check/0.2"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    try:
        entries = parse_index_xml(tmp)
        if len(entries) < 1000:
            raise ValueError(f"下载内容只解析出 {len(entries)} 条 rfc-entry，疑似不是完整索引")
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(dest)
    return dest


def load_snapshot(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "entries" in data:
        return data["entries"]
    return data


def parse_card_frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    block = text[3:end].strip()
    meta: dict[str, Any] = {}
    current_list_key = None
    for line in block.splitlines():
        if re.match(r"^#", line):
            continue
        m_list_item = re.match(r"^\s+-\s+(.+)$", line)
        if m_list_item and current_list_key:
            meta.setdefault(current_list_key, []).append(m_list_item.group(1).strip())
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            current_list_key = None
            continue
        key, val = m.group(1), m.group(2).strip()
        # normalize underscore aliases to index-style hyphen keys
        aliases = {
            "obsoleted_by": "obsoleted-by",
            "updated_by": "updated-by",
            "is_also": "is-also",
            "current_status": "current-status",
            "publication_status": "publication-status",
            "doc_id": "doc-id",
        }
        key = aliases.get(key, key)
        if val == "[]":
            meta[key] = []
            current_list_key = None
        elif val == "":
            # Ambiguous: empty scalar vs list start. Peek is hard; treat as list start
            # only for known list fields, else empty string.
            if key in REL_KEYS or key in ("is-also",):
                current_list_key = key
                meta[key] = []
            else:
                meta[key] = ""
                current_list_key = None
        else:
            meta[key] = val.strip('"')
            current_list_key = None
    return meta


def norm_doc(s: str) -> str:
    s = s.strip().upper().replace(" ", "")
    if s.isdigit():
        return f"RFC{int(s)}"
    if s.startswith("RFC"):
        num = s[3:].lstrip("0") or "0"
        return f"RFC{int(num)}" if num.isdigit() else s
    return s


def norm_list(vals: list[str] | None) -> list[str]:
    if not vals:
        return []
    return sorted({norm_doc(v) for v in vals})


def card_doc_id(meta: dict[str, Any], path: Path) -> str | None:
    if "doc_id" in meta:
        return norm_doc(str(meta["doc_id"]))
    if "rfc" in meta:
        return f"RFC{int(meta['rfc'])}"
    m = re.search(r"rfc(\d+)", path.stem, re.I)
    return f"RFC{int(m.group(1))}" if m else None


def compare_entry(old: dict[str, Any] | None, new: dict[str, Any]) -> list[str]:
    changes: list[str] = []
    if old is None:
        changes.append("snapshot 中无此文档（新出现于当前索引对照集）")
        return changes
    for key in REL_KEYS:
        o = norm_list(old.get(key))
        n = norm_list(new.get(key))
        if o != n:
            changes.append(f"{key}: {o} → {n}")
    for key in ("current-status", "title"):
        if (old.get(key) or "") != (new.get(key) or ""):
            changes.append(f"{key}: {old.get(key)!r} → {new.get(key)!r}")
    o_also = norm_list(old.get("is-also"))
    n_also = norm_list(new.get("is-also"))
    if o_also != n_also:
        changes.append(f"is-also: {o_also} → {n_also}")
    return changes


def _as_list(v: Any) -> list[str]:
    if not v:
        return []
    if isinstance(v, str):
        return [v]
    return list(v)


def build_tracked_set(
    tracked: list[tuple[Path, str, dict[str, Any]]],
    index_entries: dict[str, dict[str, Any]],
) -> tuple[set[str], set[str]]:
    """返回 (卡片文档集合, 快照应保留的跟踪集合)。

    跟踪集合 = 有卡片的 RFC
             + 卡片 frontmatter 关系字段里直接引用到的文档
             + 这些卡片文档在当前索引中的关系字段（obsoletes / obsoleted-by /
               updates / updated-by）直接引用到的文档。
    第三项用于覆盖 frontmatter 中被截断的长列表（如 RFC 8996、RFC 10015 的 updates）。
    新文档更新已跟踪标准时，变化体现在已跟踪文档自身的 updated-by / obsoleted-by，
    因此不需要全量快照。
    """
    card_docs = {doc for _, doc, _ in tracked}
    keep = set(card_docs)
    for _, doc, meta in tracked:
        for key in REL_KEYS:
            for item in _as_list(meta.get(key)):
                keep.add(norm_doc(str(item)))
        idx = index_entries.get(doc)
        if idx:
            for key in REL_KEYS:
                for item in idx.get(key) or []:
                    keep.add(norm_doc(str(item)))
    return card_docs, keep


def doc_sort_key(x: str) -> tuple[int, str]:
    digits = re.sub(r"\D", "", x)
    return (int(digits) if digits else 0, x)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", type=Path, help="本地 rfc-index.xml 路径")
    ap.add_argument(
        "--download",
        action="store_true",
        help="从官方下载 rfc-index.xml（默认存临时目录，不写进仓库）",
    )
    ap.add_argument(
        "--download-to",
        type=Path,
        default=None,
        help="下载保存路径（默认：系统临时目录下的 standards-skill/rfc-index.xml）",
    )
    ap.add_argument(
        "--periodic",
        action="store_true",
        help="定期检查模式：下载官方索引（失败则回退 --fallback-index），"
        "与收窄后的快照比较并写报告；不写快照、不改卡片。发现待复核项时退出码为 1",
    )
    ap.add_argument(
        "--fallback-index",
        type=Path,
        default=None,
        help="--periodic 下载失败时使用的本地 rfc-index.xml（报告中会标明是回退）",
    )
    ap.add_argument(
        "--index-url",
        default="https://www.rfc-editor.org/rfc-index.xml",
    )
    ap.add_argument(
        "--snapshot",
        type=Path,
        default=Path("snapshots/rfc-relations.json"),
    )
    ap.add_argument(
        "--cards-dir",
        type=Path,
        default=Path("catalog/cards"),
    )
    ap.add_argument("--report", type=Path, help="写入 Markdown 报告")
    ap.add_argument(
        "--write-snapshot",
        action="store_true",
        help="用当前索引重写 relations 快照，只写跟踪集合（仍不改卡片）",
    )
    ap.add_argument(
        "--stale-days",
        type=int,
        default=7,
        help="卡片 index_date 超过该天数则提示当场再查（默认 7）",
    )
    args = ap.parse_args()

    index_origin = ""
    download_error = ""
    if args.periodic:
        if args.write_snapshot:
            print("--periodic 不与 --write-snapshot 同用（定期检查不改快照）", file=sys.stderr)
            return 2
        dest = args.download_to or (Path(tempfile.gettempdir()) / "standards-skill" / "rfc-index.xml")
        try:
            print(f"downloading {args.index_url} -> {dest}", file=sys.stderr)
            index_path = download_index(args.index_url, dest)
            index_origin = f"官方下载 {args.index_url}"
        except Exception as exc:  # 网络 / 代理 / 解析失败
            download_error = f"{type(exc).__name__}: {exc}"
            print(f"download failed: {download_error}", file=sys.stderr)
            fb = args.fallback_index or args.index
            if fb and Path(fb).exists():
                index_path = Path(fb)
                index_origin = f"回退到本地索引 {fb}（官方下载失败：{download_error}）"
            else:
                print("官方下载失败，且没有可用的本地回退索引", file=sys.stderr)
                if args.report:
                    args.report.parent.mkdir(parents=True, exist_ok=True)
                    args.report.write_text(
                        "# 更新检查报告\n\n- 结果：**检查未完成**：官方索引下载失败"
                        f"（{download_error}），且没有可用的本地回退索引。\n",
                        encoding="utf-8",
                    )
                return 3
        if not args.report:
            args.report = Path("reports") / f"update-check-{datetime.now().strftime('%F')}.md"
    elif args.download:
        dest = args.download_to or (Path(tempfile.gettempdir()) / "standards-skill" / "rfc-index.xml")
        print(f"downloading {args.index_url} -> {dest}", file=sys.stderr)
        index_path = download_index(args.index_url, dest)
        index_origin = f"官方下载 {args.index_url}"
    elif args.index:
        index_path = args.index
        index_origin = "本地索引文件"
    else:
        print("需要 --index、--download 或 --periodic", file=sys.stderr)
        return 2

    new_entries = parse_index_xml(index_path)
    if not new_entries:
        print(f"索引 {index_path} 未解析出任何 rfc-entry", file=sys.stderr)
        return 2
    snapshot_entries = load_snapshot(args.snapshot) if args.snapshot.exists() else {}

    cards = sorted(args.cards_dir.glob("rfc*.md"))
    tracked: list[tuple[Path, str, dict[str, Any]]] = []
    for path in cards:
        meta = parse_card_frontmatter(path)
        doc = card_doc_id(meta, path)
        if not doc:
            continue
        tracked.append((path, doc, meta))

    # 关注集合 = 跟踪集合（卡片 + 卡片/索引关系字段直接引用的文档）
    card_docs, interest = build_tracked_set(tracked, new_entries)

    now = datetime.now().astimezone()
    lines: list[str] = []
    lines.append(f"# 更新检查报告")
    lines.append("")
    lines.append(f"- 生成时间：{now.isoformat(timespec='seconds')}")
    lines.append(f"- 索引文件：`{index_path}`（来源：{index_origin}）")
    lines.append(
        f"- 快照：`{args.snapshot}`（存在={args.snapshot.exists()}，条目数={len(snapshot_entries)}）"
    )
    lines.append(
        f"- 关注集合：{len(interest)} 个文档（{len(card_docs)} 张卡片 + 关系字段直接引用的文档）"
    )
    lines.append(f"- 卡片目录：`{args.cards_dir}`（{len(tracked)} 张）")
    lines.append(f"- 脚本行为：只报告；**不改写**卡片人工判断")
    lines.append("")

    # Snapshot vs index for interested docs
    lines.append("## 1. 快照 → 当前索引：关系变化（关注集合）")
    lines.append("")
    any_change = False
    for doc in sorted(interest, key=doc_sort_key):
        new = new_entries.get(doc)
        old = snapshot_entries.get(doc)
        if new is None:
            lines.append(f"- **{doc}**：当前索引中未找到")
            any_change = True
            continue
        changes = compare_entry(old, new)
        if changes:
            any_change = True
            lines.append(f"- **{doc}**：")
            for c in changes:
                lines.append(f"  - {c}")
    if not any_change:
        lines.append("- （关注集合内无关系差异）")
    lines.append("")

    # Cards needing human review
    lines.append("## 2. 卡片待复核清单")
    lines.append("")
    review_rows: list[str] = []
    for path, doc, meta in tracked:
        reasons: list[str] = []
        new = new_entries.get(doc)
        if new is None:
            reasons.append("索引中无此 RFC")
        else:
            # card frontmatter vs index
            for key in REL_KEYS:
                card_list = meta.get(key) or []
                if isinstance(card_list, str):
                    card_list = [card_list]
                # card may intentionally truncate long updates lists
                idx_list = norm_list(new.get(key))
                card_norm = norm_list(list(card_list))
                if key in ("updates",) and len(idx_list) > 20:
                    # only flag if card claims a value not in index, or misses obsoleted-by/updated-by
                    missing_in_index = [x for x in card_norm if x not in idx_list]
                    if missing_in_index:
                        reasons.append(f"卡片 {key} 含索引中不存在的项: {missing_in_index}")
                else:
                    if card_norm != idx_list:
                        # For updates with huge lists, if card is subset OK unless obsoleted-by/updated-by mismatch
                        if key == "updates" and set(card_norm).issubset(set(idx_list)) and card_norm:
                            pass
                        elif key == "updates" and not card_norm and idx_list:
                            pass  # empty on short cards allowed? better note
                        else:
                            if key in ("obsoleted-by", "updated-by", "obsoletes") or card_norm != idx_list:
                                if not (key == "updates" and set(card_norm).issubset(set(idx_list))):
                                    reasons.append(
                                        f"卡片 {key} 与索引不一致: card={card_norm} index={idx_list}"
                                    )
            # always hard-check critical fields
            for key in ("obsoleted-by", "updated-by", "obsoletes"):
                card_list = meta.get(key) or []
                if isinstance(card_list, str):
                    card_list = [card_list]
                if norm_list(list(card_list)) != norm_list(new.get(key)):
                    # replace softer message
                    msg = f"关键字段 {key} 不一致: card={norm_list(list(card_list))} index={norm_list(new.get(key))}"
                    if msg not in reasons:
                        reasons.append(msg)

            # snapshot change touching this card
            old = snapshot_entries.get(doc)
            ch = compare_entry(old, new)
            if ch and not (len(ch) == 1 and "snapshot 中无此文档" in ch[0] and old is None):
                # if first bootstrap equal, ch empty; if old missing entirely vs same content first run — 
                if old is not None and ch:
                    reasons.append("相对快照发生关系变化: " + "; ".join(ch))
                elif old is None:
                    # new doc relative to snapshot interest — still note
                    pass

            # if this card's successor appeared / obsoleted
            if new.get("obsoleted-by"):
                for succ in new["obsoleted-by"]:
                    succ_n = norm_doc(succ)
                    succ_card = args.cards_dir / f"rfc{int(re.sub(r'\D', '', succ_n))}.md"
                    if not succ_card.exists():
                        reasons.append(f"已被 {succ_n} 取代，但缺少后继卡片 {succ_card.name}")

        # stale index_date
        idx_date = meta.get("index_date")
        if idx_date:
            try:
                d = datetime.strptime(str(idx_date)[:10], "%Y-%m-%d").date()
                age = (now.date() - d).days
                if age > args.stale_days:
                    reasons.append(
                        f"index_date={idx_date} 已 {age} 天（>{args.stale_days}），使用前建议当场再查官方索引"
                    )
            except ValueError:
                reasons.append(f"index_date 无法解析: {idx_date!r}")

        if reasons:
            # dedupe
            uniq = []
            for r in reasons:
                if r not in uniq:
                    uniq.append(r)
            review_rows.append(f"- `{path.name}` ({doc}):")
            for r in uniq:
                review_rows.append(f"  - {r}")

    if review_rows:
        lines.extend(review_rows)
    else:
        lines.append("- （未发现必须复核项：卡片关键关系字段与当前索引一致，且未超期）")
    lines.append("")

    # Current machine summary for tracked cards
    lines.append("## 3. 跟踪卡片的当前索引关系摘要")
    lines.append("")
    lines.append("| RFC | status | obsoleted-by | updated-by |")
    lines.append("|-----|--------|--------------|------------|")
    for path, doc, meta in tracked:
        new = new_entries.get(doc) or {}
        ob = ", ".join(new.get("obsoleted-by") or []) or "—"
        up = ", ".join(new.get("updated-by") or []) or "—"
        st = new.get("current-status") or "?"
        lines.append(f"| {doc} | {st} | {ob} | {up} |")
    lines.append("")
    lines.append("## 4. 说明")
    lines.append("")
    lines.append("- `current-status` 是 RFC Editor 索引中的类别字段，不是「是否现行」结论。")
    lines.append("- 本报告不会、也不应自动改写卡片「人工判断」章节。")
    lines.append("- 评估引导仍是建议，见 `catalog/evaluation-guide.md`。")
    lines.append("")

    report_text = "\n".join(lines) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report_text, encoding="utf-8")
        print(f"wrote report {args.report}", file=sys.stderr)
    print(report_text)

    needs_review = bool(review_rows)
    if args.write_snapshot:
        snap_entries = {d: new_entries[d] for d in sorted(interest, key=doc_sort_key) if d in new_entries}
        payload = {
            "source": "https://www.rfc-editor.org/rfc-index.xml",
            "index_used": (
                str(index_path) if not Path(index_path).is_absolute()
                else f"{Path(index_path).name} (local absolute path omitted; see source URL)"
            ),
            "extracted_at": now.isoformat(timespec="seconds"),
            "scope": "tracked-only",
            "scope_note": (
                "只保留有卡片的 RFC，以及这些卡片（frontmatter 与索引关系字段）"
                "直接引用到的文档；不是全量 RFC 索引。"
            ),
            "index_rfc_count": len(new_entries),
            "card_docs": sorted(card_docs, key=doc_sort_key),
            "rfc_count": len(snap_entries),
            "entries": snap_entries,
        }
        args.snapshot.parent.mkdir(parents=True, exist_ok=True)
        args.snapshot.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"wrote snapshot {args.snapshot} ({len(snap_entries)} entries, tracked-only)", file=sys.stderr)

    if args.periodic:
        if download_error:
            # 没拿到官方索引：无论是否用了本地回退，都不能当作「已对照官方」
            return 3
        return 1 if needs_review else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
