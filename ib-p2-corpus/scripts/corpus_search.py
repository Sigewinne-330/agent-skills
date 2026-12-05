#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
corpus_search.py — 自包含客观原文检索与切片读取工具
覆盖作品：《呼兰河传》（萧红）、《喧哗与骚动》（威廉·福克纳，李文俊译）
零第三方依赖，基于脚本自身相对路径自动定位 ../resources/*.jsonl。
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
RES_DIR = SKILL_ROOT / "resources"


def load_all_chunks() -> List[Dict]:
    chunks: List[Dict] = []
    for stem in ("hulanhe_chunks", "sound_fury_chunks"):
        json_path = RES_DIR / f"{stem}.json"
        jsonl_path = RES_DIR / f"{stem}.jsonl"
        if json_path.exists():
            chunks.extend(json.loads(json_path.read_text(encoding="utf-8")))
        elif jsonl_path.exists():
            with jsonl_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        chunks.append(json.loads(line))
        else:
            sys.stderr.write(f"[错误] 找不到语料文件: {json_path}\n")
            sys.exit(1)
    return chunks


def match_book(chunk: Dict, book_arg: Optional[str]) -> bool:
    if not book_arg or book_arg.lower() in ("all", "both", "*"):
        return True
    b = book_arg.strip().lower()
    if b in ("hlh", "hulan", "hulanhe", "呼兰", "呼兰河", "呼兰河传"):
        return chunk["book"] == "呼兰河传"
    if b in ("sf", "sound", "sound_fury", "soundfury", "喧哗", "喧哗与骚动", "福克纳"):
        return chunk["book"] == "喧哗与骚动"
    return b in chunk["book"].lower()


CN_DIGITS = {
    "1": "第一章", "01": "第一章", "c01": "第一章", "c1": "第一章",
    "2": "第二章", "02": "第二章", "c02": "第二章", "c2": "第二章",
    "3": "第三章", "03": "第三章", "c03": "第三章", "c3": "第三章",
    "4": "第四章", "04": "第四章", "c04": "第四章", "c4": "第四章",
    "5": "第五章", "05": "第五章", "c05": "第五章", "c5": "第五章",
    "6": "第六章", "06": "第六章", "c06": "第六章", "c6": "第六章",
    "7": "第七章", "07": "第七章", "c07": "第七章", "c7": "第七章",
    "ep": "尾声", "尾声": "尾声",
}

SF_PART_ALIASES = {
    "p1": "P1", "第一部": "P1", "第一章": "P1", "班吉": "P1", "1928-04-07": "P1", "4月7日": "P1",
    "p2": "P2", "第二部": "P2", "第二章": "P2", "昆丁": "P2", "1910-06-02": "P2", "6月2日": "P2",
    "p3": "P3", "第三部": "P3", "第三章": "P3", "杰生": "P3", "1928-04-06": "P3", "4月6日": "P3",
    "p4": "P4", "第四部": "P4", "第四章": "P4", "迪尔西": "P4", "1928-04-08": "P4", "4月8日": "P4",
    "ap": "AP", "附录": "AP", "家谱": "AP",
}


def match_chapter(chunk: Dict, ch_arg: Optional[str]) -> bool:
    if not ch_arg:
        return True
    q = ch_arg.strip().lower()
    if chunk["book"] == "呼兰河传":
        mapped = CN_DIGITS.get(q)
        if mapped:
            return chunk["chapter"] == mapped
        return q in chunk["chapter"].lower() or q in chunk["id"].lower()
    else:
        mapped = SF_PART_ALIASES.get(q)
        if mapped:
            return chunk.get("part_code") == mapped
        return (
            q in chunk.get("part_code", "").lower()
            or q in chunk["chapter"].lower()
            or q in chunk["id"].lower()
        )


def expand_id_specs(specs: List[str], chunks: List[Dict]) -> List[int]:
    """
    Supports:
    - Exact ID: HLH-C05-S04b, SF-P1-U02
    - Prefix match (auto-expands sub-slices): HLH-C05-S04 -> HLH-C05-S04a..g
    - Range: HLH-C06-S07..S10 or HLH-C06-S07..HLH-C06-S10 or SF-P1-U01..U04
    Returns ordered deduplicated list of indices into `chunks`.
    """
    id_to_idx = {c["id"].upper(): i for i, c in enumerate(chunks)}
    result_indices: List[int] = []

    def resolve_single_or_prefix(token: str) -> List[int]:
        t = token.strip().upper()
        if t in id_to_idx:
            return [id_to_idx[t]]
        # Prefix match (e.g., HLH-C05-S04 matches HLH-C05-S04a, HLH-C05-S04b...)
        matches = [
            i for i, c in enumerate(chunks)
            if c["id"].upper().startswith(t)
            and (len(c["id"]) == len(t) or c["id"][len(t)].isalpha() or c["id"][len(t)] == "-")
        ]
        return matches

    for raw in specs:
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            if ".." in part:
                left, right = part.split("..", 1)
                left_u = left.strip().upper()
                right_u = right.strip().upper()
                # If right is shorthand like "S10" or "U05", inherit prefix from left
                if "-" not in right_u and "-" in left_u:
                    prefix = left_u.rsplit("-", 1)[0]
                    right_u = f"{prefix}-{right_u}"
                l_idxs = resolve_single_or_prefix(left_u)
                r_idxs = resolve_single_or_prefix(right_u)
                if not l_idxs or not r_idxs:
                    sys.stderr.write(f"[警告] 无法解析切片范围: {part}\n")
                    continue
                start_i = min(l_idxs)
                end_i = max(r_idxs)
                if start_i <= end_i and chunks[start_i]["book"] == chunks[end_i]["book"]:
                    result_indices.extend(range(start_i, end_i + 1))
                else:
                    sys.stderr.write(f"[警告] 范围跨书或顺序颠倒: {part}\n")
            else:
                idxs = resolve_single_or_prefix(part)
                if not idxs:
                    sys.stderr.write(f"[警告] 未找到切片 ID: {part}\n")
                else:
                    result_indices.extend(idxs)

    seen = set()
    dedup = []
    for i in result_indices:
        if i not in seen:
            seen.add(i)
            dedup.append(i)
    return dedup


def format_chunk_read(chunk: Dict, with_markers: bool = False, no_notes: bool = False) -> str:
    out = []
    lr = chunk["line_range"]
    head = f"=== [{chunk['id']}] 《{chunk['book']}》 {chunk['chapter']}"
    if chunk.get("section"):
        head += f" · {chunk['section']}"
    head += f" (原书行号 L{lr[0]}-L{lr[1]} | {chunk['char_count']}字) ==="
    out.append(head)

    meta_parts = []
    if chunk.get("narrator"):
        meta_parts.append(f"叙述形态: {chunk['narrator']}")
    elif chunk.get("perspective"):
        meta_parts.append(f"叙述形态: {chunk['perspective']}")
    if chunk.get("setting"):
        meta_parts.append(f"场景: {chunk['setting']}")
    if chunk.get("time_planes"):
        meta_parts.append("涉及时间: " + " / ".join(chunk["time_planes"]))
    if chunk.get("characters"):
        meta_parts.append("人物: " + "、".join(chunk["characters"]))
    if meta_parts:
        out.append("【客观定位】" + " | ".join(meta_parts))
    if chunk.get("summary"):
        out.append(f"【本片纪要】{chunk['summary']}")

    out.append("\n【原文正文】")
    if with_markers and chunk.get("annotated_text"):
        out.append(chunk["annotated_text"])
    else:
        out.append(chunk["text"])

    notes = chunk.get("factual_notes") or []
    if notes and not no_notes:
        out.append("\n【客观背景与时空指代注（非作者原文，严禁作为原文词句引用）】")
        for n in notes:
            out.append(f"  - [注{n['num']} / 原书L{n['line']}] {n['note']}")

    out.append("")
    return "\n".join(out)


def cmd_read(args: argparse.Namespace, chunks: List[Dict]) -> None:
    base_idxs = expand_id_specs(args.ids, chunks)
    if not base_idxs:
        sys.stderr.write("未匹配到任何有效切片 ID。可用 `toc` 或 `filter` 查询有效 ID。\n")
        sys.exit(1)

    final_idxs = set()
    for i in base_idxs:
        bname = chunks[i]["book"]
        for offset in range(-args.neighbor, args.neighbor + 1):
            j = i + offset
            if 0 <= j < len(chunks) and chunks[j]["book"] == bname:
                final_idxs.add(j)

    for i in sorted(final_idxs):
        print(format_chunk_read(chunks[i], with_markers=args.with_markers, no_notes=args.no_notes))


def find_proximity_spans(text: str, regexes: List[re.Pattern], window: int) -> List[Tuple[int, int]]:
    """
    Finds character spans (start, end) in `text` where ALL `regexes` match within `window` characters.
    If len(regexes) == 1, returns all matches of regexes[0].
    """
    if len(regexes) == 1:
        return [(m.start(), m.end()) for m in regexes[0].finditer(text)]

    # Gather matches for each regex
    all_matches = [[(m.start(), m.end()) for m in rx.finditer(text)] for rx in regexes]
    if any(not ml for ml in all_matches):
        return []

    # Anchor on the rarest pattern for speed
    anchor_idx = min(range(len(all_matches)), key=lambda idx: len(all_matches[idx]))
    spans: List[Tuple[int, int]] = []

    for a_start, a_end in all_matches[anchor_idx]:
        min_s = a_start
        max_e = a_end
        ok = True
        for idx, ml in enumerate(all_matches):
            if idx == anchor_idx:
                continue
            # Find closest match to (a_start, a_end)
            best = None
            best_span = None
            for s, e in ml:
                ns = min(min_s, s)
                ne = max(max_e, e)
                if ne - ns <= window:
                    if best_span is None or (ne - ns) < best_span:
                        best_span = ne - ns
                        best = (ns, ne)
                if s > a_end + window:
                    break
            if best is None:
                ok = False
                break
            min_s, max_e = best
        if ok:
            # Deduplicate overlapping spans
            if spans and min_s <= spans[-1][1] + 20:
                spans[-1] = (min(spans[-1][0], min_s), max(spans[-1][1], max_e))
            else:
                spans.append((min_s, max_e))

    return spans


def cmd_search(args: argparse.Namespace, chunks: List[Dict]) -> None:
    try:
        regexes = [re.compile(p) for p in args.patterns]
    except re.error as e:
        sys.stderr.write(f"[正则表达式错误] {e}\n")
        sys.exit(1)

    total_hits = 0
    matched_chunks = 0

    for c in chunks:
        if not match_book(c, args.book) or not match_chapter(c, args.chapter):
            continue
        if args.char:
            chars_joined = " | ".join(c.get("characters", []))
            if args.char not in chars_joined:
                continue

        text = c["text"]
        spans = find_proximity_spans(text, regexes, args.near)
        if not spans:
            continue

        matched_chunks += 1
        for s, e in spans:
            total_hits += 1
            if total_hits > args.max:
                break
            ctx_s = max(0, s - args.context)
            ctx_e = min(len(text), e + args.context)
            prefix = "…" if ctx_s > 0 else ""
            suffix = "…" if ctx_e < len(text) else ""
            snippet = text[ctx_s:ctx_e].replace("\n", " / ")

            lr = c["line_range"]
            loc_info = f"{c['chapter']}" + (f"·{c['section']}" if c.get("section") else "")
            extra = []
            if c.get("time_planes"):
                extra.append("时间:" + ",".join(c["time_planes"][:2]))
            if c.get("characters"):
                extra.append("人物:" + "、".join(c["characters"][:6]))
            extra_str = (" | " + " | ".join(extra)) if extra else ""

            print(f"[{c['id']}] 《{c['book']}》{loc_info} (L{lr[0]}-L{lr[1]}){extra_str}")
            print(f"  摘录: {prefix}{snippet}{suffix}\n")

        if total_hits > args.max:
            break

    if total_hits == 0:
        print("未找到匹配的原文段落。可尝试放宽关键词、增大 `--near` 窗口，或改用 `filter` 查询。")
    elif total_hits > args.max:
        print(f"（已显示前 {args.max} 条命中；可通过 `--max` 调大上限，或用 `--book`/`--chapter`/`--char` 缩小范围）")
    else:
        print(f"共命中 {total_hits} 处原文（分布于 {matched_chunks} 个切片中）。使用 `read <ID>` 可调阅完整切片。")


def cmd_filter(args: argparse.Namespace, chunks: List[Dict]) -> None:
    results = []
    for c in chunks:
        if not match_book(c, args.book) or not match_chapter(c, args.chapter):
            continue
        if args.char:
            # Match against disambiguated character list
            q_chars = [x.strip() for x in re.split(r"[,，|]", args.char) if x.strip()]
            c_chars = c.get("characters", [])
            if not all(any(qc in cc for cc in c_chars) for qc in q_chars):
                continue
        if args.object:
            rx = re.compile(args.object)
            objs_str = " ".join(c.get("locations_objects", [])) + " " + c.get("setting", "")
            if not rx.search(objs_str) and not rx.search(c.get("summary", "")):
                continue
        if args.year:
            tp_str = " ".join(c.get("time_planes", [])) + " " + c.get("setting", "") + " " + c.get("summary", "")
            if args.year not in tp_str:
                continue
        if args.query:
            rx = re.compile(args.query)
            blob = " ".join([
                c.get("summary", ""),
                " ".join(c.get("characters", [])),
                " ".join(c.get("locations_objects", [])),
                " ".join(c.get("time_planes", [])),
            ])
            if not rx.search(blob):
                continue
        results.append(c)

    if not results:
        print("没有符合筛选条件的切片。")
        return

    print(f"筛选命中 {len(results)} 个切片：\n")
    for c in results[: args.max]:
        lr = c["line_range"]
        sec = f"·{c['section']}" if c.get("section") else ""
        tp = f" | 时间: {'/'.join(c['time_planes'])}" if c.get("time_planes") else (f" | 场景: {c['setting']}" if c.get("setting") else "")
        chars = f" | 人物: {'、'.join(c['characters'])}" if c.get("characters") else ""
        print(f"- {c['id']} | 《{c['book']}》{c['chapter']}{sec} (L{lr[0]}-L{lr[1]}, {c['char_count']}字){tp}{chars}")
        if c.get("summary"):
            print(f"  纪要: {c['summary']}")
    if len(results) > args.max:
        print(f"\n（仅展示前 {args.max} 条，共 {len(results)} 条；可加 `--max 100` 查看全部）")


def cmd_toc(args: argparse.Namespace, chunks: List[Dict]) -> None:
    for bname in ("呼兰河传", "喧哗与骚动"):
        bchunks = [c for c in chunks if c["book"] == bname and match_book(c, args.book)]
        if not bchunks:
            continue
        tot_chars = sum(c["char_count"] for c in bchunks)
        print(f"=== 《{bname}》 共 {len(bchunks)} 个切片 | 正文总字数 {tot_chars:,} ===")
        groups: Dict[str, List[Dict]] = {}
        for c in bchunks:
            groups.setdefault(c["chapter"], []).append(c)
        for ch, g in groups.items():
            c_chars = sum(x["char_count"] for x in g)
            print(
                f"  - {ch}: {len(g)} 片 ({g[0]['id']} .. {g[-1]['id']}) "
                f"| 原书 L{g[0]['line_range'][0]}-L{g[-1]['line_range'][1]} | {c_chars:,} 字"
            )
        print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="《呼兰河传》与《喧哗与骚动》客观原文检索与切片读取工具"
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    # read
    pr = sub.add_parser("read", help="按切片 ID（支持多 ID、前缀展开与范围如 HLH-C06-S07..S10）读取原文")
    pr.add_argument("ids", nargs="+", help="切片 ID 或范围，例如 HLH-C05-S04b 或 SF-P1-U01..U03")
    pr.add_argument("--neighbor", "-n", type=int, default=0, help="同时读取前后相邻 N 个切片（默认 0）")
    pr.add_argument("--with-markers", action="store_true", help="在正文中显示原书注释标号 [n]")
    pr.add_argument("--no-notes", action="store_true", help="不附带底部的客观时空与指代注释")

    # search
    ps = sub.add_parser("search", help="原文多词近邻共现搜索或正则表达式检索")
    ps.add_argument("patterns", nargs="+", help="一个或多个关键词/正则表达式；传多个词时搜索它们在 --near 字窗口内同时出现的段落")
    ps.add_argument("--book", "-b", help="限定书目：hlh（呼兰河传）或 sf（喧哗与骚动）")
    ps.add_argument("--chapter", "-c", help="限定章节：如 C05 / 第五章 / P1 / P2 / 班吉 / 昆丁 / AP")
    ps.add_argument("--char", help="限定包含某人物的切片（如 小昆丁 / 凯蒂 / 有二伯）")
    ps.add_argument("--near", type=int, default=120, help="多关键词共现的最大字符跨度窗口（默认 120）")
    ps.add_argument("--context", type=int, default=85, help="命中片段前后展示的上下文字符数（默认 85）")
    ps.add_argument("--max", type=int, default=20, help="最多显示的命中条数（默认 20）")

    # filter
    pf = sub.add_parser("filter", help="按消歧人物、具体物象、客观年份或纪要词筛选切片列表")
    pf.add_argument("--book", "-b", help="限定书目：hlh 或 sf")
    pf.add_argument("--chapter", "-c", help="限定章节：如 C03 / P1 / P4 / AP")
    pf.add_argument("--char", help="人物名（支持逗号分隔多人物共现，如 '凯蒂,班吉' 或 '小昆丁'）")
    pf.add_argument("--object", "-o", help="具体场所或物象词/正则（如 '怀表|钟' 或 '后花园'）")
    pf.add_argument("--year", "-y", help="涉及的客观年份或时令（如 '1898' / '1909' / '1928'）")
    pf.add_argument("--query", "-q", help="在事实纪要与客观标签中正则搜索")
    pf.add_argument("--max", type=int, default=40, help="最多显示切片数（默认 40）")

    # toc
    pt = sub.add_parser("toc", help="查看两书章节切片总览表")
    pt.add_argument("--book", "-b", help="限定书目：hlh 或 sf")

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    chunks = load_all_chunks()

    if args.cmd == "read":
        cmd_read(args, chunks)
    elif args.cmd == "search":
        cmd_search(args, chunks)
    elif args.cmd == "filter":
        cmd_filter(args, chunks)
    elif args.cmd == "toc":
        cmd_toc(args, chunks)


if __name__ == "__main__":
    main()
