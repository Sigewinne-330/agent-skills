---
name: ib-p2-corpus
description: >-
  提供萧红《呼兰河传》与福克纳《喧哗与骚动》（李文俊译本）的客观章节事实索引、时空与人物消歧对照表及完整原文检索工具。当用户讨论这两部作品、准备 IB 中文 A Paper 2 文本分析、核实故事情节与时间线，或需要查找、核对、引用两书原文段落时使用。
---

# 《呼兰河传》与《喧哗与骚动》原文索引与检索工具

本技能包内含萧红《呼兰河传》（85 个切片，96,654 字）与威廉·福克纳《喧哗与骚动》（李文俊译本，122 个切片，202,269 字）的**纯客观事实导航索引**与**完整原文语料库**。本工具仅负责提供客观文本脉络与精确原文，不包含任何预设的文学评论或论述观点。

## 目录结构（均位于本 `SKILL.md` 所在目录下）

- **客观事实索引（`./references/`）**
  - [00_macro_map.md](./references/00_macro_map.md)：**首选入口**——两书超轻量全局章节结构与五部段落簇速览图（约 4,500 字，单次可读完）。
  - [01_hulanhe_index.md](./references/01_hulanhe_index.md)：《呼兰河传》七章及尾声 85 片逐片客观事实纪要（顶部附章节精确行号，可分段读取）。
  - [02_sound_fury_index.md](./references/02_sound_fury_index.md)：《喧哗与骚动》客观年代事件×五部切片对照表，以及 122 片逐片纪要与时空切换点（顶部附各部精确行号）。
  - [03_entity_concordance.md](./references/03_entity_concordance.md)：两书人物关系与同名消歧表（如区分哥哥`昆丁(兄)`与外甥女`小昆丁(女)`、班吉三任照看人对应年份、李文俊译名速查）及具体场景/物象出处切片表。
- **完整原文语料（`./resources/`，全部随包自包含，不依赖任何外部目录）**
  - [hulanhe_full.txt](./resources/hulanhe_full.txt) / [sound_fury_full.txt](./resources/sound_fury_full.txt)：带 `[切片ID]` 锚点标题的干净原文全文（供不支持执行 Python 的客户端直接按切片 ID 或关键词读取原文）。
  - [hulanhe_chunks.json](./resources/hulanhe_chunks.json) / [sound_fury_chunks.json](./resources/sound_fury_chunks.json)：结构化原文切片库（供 `corpus_search.py` 毫秒级检索调用）。
- **检索脚本（`./scripts/corpus_search.py`）**：零外部依赖 Python 3 CLI，自动通过相对路径读取 `./resources/*_chunks.json`，可在任意工作目录直接调用。

---

## 标准检索与原文调取流程

1. **全局定位（先查 `references/` 索引）**
   - 需要把握全书结构、梳理情节发展或查找特定人物、事件、物象出现在哪些章节时，优先读取 `./references/` 下对应的 Markdown 索引文件，锁定候选切片 ID（如 `HLH-C05-S04b`、`SF-P1-U14`）。
   - 涉及《喧哗与骚动》跨章节同一事件对比或意识流年份确认时，先查 [02_sound_fury_index.md](./references/02_sound_fury_index.md) 顶部的年代对照表与 [03_entity_concordance.md](./references/03_entity_concordance.md) 的同名消歧表。

2. **按切片 ID 调取完整原文（优先用脚本 `read`，无终端环境则直接读 `./resources/*_full.txt`）**
   - **若环境无法执行 Python 脚本**（如部分云端/桌面端 App 模式）：直接在 `./resources/hulanhe_full.txt` 或 `./resources/sound_fury_full.txt` 中按 `[切片ID]`（如 `=== [SF-P1-U14]`）或关键词检索并核对原文。
   - **若环境支持终端/Python**：将 `<SKILL_DIR>` 替换为本 `SKILL.md` 所在的实际目录路径：
   ```bash
   # 读取单个或多个切片（支持前缀自动展开，如 HLH-C05-S04 会展开 S04a..g）
   python3 "<SKILL_DIR>/scripts/corpus_search.py" read HLH-C03-S02 SF-P1-U02

   # 读取连续切片范围（如读取第六章第七至十节，或连带前后相邻 1 片）
   python3 "<SKILL_DIR>/scripts/corpus_search.py" read HLH-C06-S07..S10
   python3 "<SKILL_DIR>/scripts/corpus_search.py" read SF-P2-U16 --neighbor 1
   ```

3. **多词近邻共现与正则搜索原文（`search`）**
   当需要定位具体词句、细节或对话时，使用 `search`。传入多个词/正则时，脚本会查找它们在 `--near` 字符窗口（默认 120 字）内**同时出现**的原文段落：
   ```bash
   # 查找《喧哗与骚动》中 80 字内同时出现“凯蒂”与“树香/雨水”的段落
   python3 "<SKILL_DIR>/scripts/corpus_search.py" search "凯蒂" "树.*香|雨水" --near 80 --book sf

   # 限定章节（如 C05 / P1 / P2 / P3 / P4 / AP）或消歧人物搜索原文
   python3 "<SKILL_DIR>/scripts/corpus_search.py" search "怀表|表针|影子" --book sf --chapter P2
   python3 "<SKILL_DIR>/scripts/corpus_search.py" search "大泥坑" --book hlh --chapter C01
   ```

4. **按消歧人物、物象或年份筛选切片（`filter`）**
   ```bash
   # 仅筛选“小昆丁(女)”出场的切片（不会混入哥哥昆丁）
   python3 "<SKILL_DIR>/scripts/corpus_search.py" filter --book sf --char "小昆丁"

   # 筛选同时出现凯蒂和班吉、且涉及 1898 年的切片
   python3 "<SKILL_DIR>/scripts/corpus_search.py" filter --book sf --char "凯蒂,班吉" --year "1898"

   # 查看两书目录与切片编号统计
   python3 "<SKILL_DIR>/scripts/corpus_search.py" toc
   ```

---

## 原文引用核实准则

- **先读原文再引用**：引用任何原句或细节前，必须通过 `corpus_search.py read` 或 `search` 调取对应切片核对字句，不得仅凭索引纪要转述冒充原文。
- **区分正文与背景注**：`read` 命令输出的 `【原文正文】` 为干净的作者原文（已去除脚注标号，可直接摘录引用）；底部附带的 `【客观背景与时空指代注】` 仅为辅助确认年代与人物指代的客观参考，**严禁将其当作作者原文引用**。
