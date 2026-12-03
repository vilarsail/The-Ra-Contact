#!/usr/bin/env python3
"""校验 study/Ra_Session_XXX_socratic.html 的结构完整性与内容规范。

用法:
    python3 .claude/skills/socratic-ra/check_socratic.py 50            # 单集
    python3 .claude/skills/socratic-ra/check_socratic.py 50-55         # 区间
    python3 .claude/skills/socratic-ra/check_socratic.py 50 51 106     # 列举

exit 0 = 全部通过; exit 1 = 有失败项（逐条打印）。

校验项:
- 骨架组件齐全（字体变量/主题变量覆盖/计数器/一口气读完/进度 key）
- 无 {{ 占位符残留；零外部依赖（无 script src / link / @import / url( / http 资源）
- 主题约定：必须有 html.dark/html.dusk 变量覆盖（嵌入站点时由站点向 <html> 注入
  主题类），但页面不得自读主题（localStorage.theme / storage 监听 / 页内主题钮），
  独立打开时无主题类、保持浅色纸面
- 无 px 字号（嵌入站点时字号须 rem 化才能响应站点字号缩放）
- 章节 4–6；每节 ≥3 个 .qa、恰好 1 张 .law、1 条 .arc、≥1 条英文引文
- 已答问答 18–24 个 + 未答之问恰好 1 个
- framenote（.fn）≥6
- 英文引文忠实性：每条 <b class="en"> 逐字核验为 split/Ra_Session_XXX.md 英文文本的有序子串
- 引文中文释义：每条英文引文 </b> 后必须紧跟（……）形式的自拟完整中译，不得裸英文；
  长引文（≥60 字符）的释义字数过少视为未完整翻译
- localStorage key 为 ra-socratic-XXX；篇幅 ≥14 KB
"""
import html
import os
import re
import sys

MIN_CHAPTERS, MAX_CHAPTERS = 4, 6
MIN_ANSWERED, MAX_ANSWERED = 18, 24
MIN_FRAMENOTES = 6
MIN_KB = 14
MIN_QUOTE_CHARS = 12

REQUIRED = [
    ("--font-article", "字体回退变量（站点字体注入约定）"),
    ("--article-scale", "字号回退变量（站点字号注入约定）"),
    ("html.dark {", "暗色主题变量覆盖（站点注入 dark 类时生效）"),
    ("html.dusk {", "黄昏主题变量覆盖（站点注入 dusk 类时生效）"),
    ('id="askedCount"', "已问计数器"),
    ('id="totalCount"', "总数计数器"),
    ('id="readAll"', "一口气读完开关"),
    ('class="unanswered"', "未答之问区块"),
    (".qa.open .a { display: block; }", "点击展开样式"),
]
FORBIDDEN = [
    ("{{", "未替换的占位符"),
    ("<script src", "外部脚本（要求零依赖）"),
    ("<link ", "外部样式/资源（要求零依赖）"),
    ("@import", "外部样式导入（要求零依赖）"),
    ("url(", "外部/内嵌资源引用（要求零依赖）"),
    ('src="http', "远程资源（要求零依赖）"),
    ('href="http', "远程链接（要求零依赖）"),
    ("<audio", "音频（本 skill 不产出）"),
    ("<video", "视频（本 skill 不产出）"),
    ("localStorage.getItem('theme')", "主题读取（主题类由站点注入，页面不自读）"),
    ("addEventListener('storage'", "storage 主题监听（主题类由站点注入，页面不自读）"),
    ("themeToggle", "页内主题切换钮（主题切换由站点负责）"),
]

CJK_RE = re.compile(r'[㐀-鿿　-〿＀-￯]')
EN_QUOTE_RE = re.compile(r'<b class="en">(.*?)</b>', re.S)
PX_FONT_RE = re.compile(r'font-size:\s*[0-9.]+px')

_DASHES = {'“': '"', '”': '"', '‘': "'", '’': "'",
           '–': '-', '—': '-', '−': '-', ' ': ' '}


def norm(s: str) -> str:
    s = html.unescape(s)
    s = re.sub(r'<[^>]+>', '', s)
    for a, b in _DASHES.items():
        s = s.replace(a, b)
    s = re.sub(r'\.\s*\.\s*\.', '...', s)
    s = s.replace('…', '...')
    s = re.sub(r'\s+', ' ', s)
    return s.strip()


def english_text(path: str) -> str:
    lines = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            if line.strip() and not CJK_RE.search(line):
                lines.append(line.strip())
    return norm(' '.join(lines))


def verify_quotes(s: str, src: str) -> list:
    errs = []
    for m in EN_QUOTE_RE.finditer(s):
        q = norm(m.group(1))
        if len(q) < MIN_QUOTE_CHARS:
            errs.append(f"引文过短/为空（{len(q)} 字符）: {q[:40]!r}")
            continue
        pos, bad = 0, None
        for frag in [f.strip() for f in q.split('...') if f.strip()]:
            if len(frag) < 6:
                continue
            hit = src.find(frag, pos)
            if hit < 0:
                bad = frag
                break
            pos = hit + len(frag)
        if bad:
            errs.append(f"英文引文非原文逐字摘录（找不到片段）: {bad[:70]!r}")
        # 中文释义：紧跟 </b> 的（……）——窗口须足够大，完整长释义不能被 60 字符截断
        rest = re.sub(r'\s+', '', s[m.end():m.end() + 4000])
        if not rest.startswith('（'):
            errs.append(f"英文引文后缺少紧跟的中文释义（应为 </b>（…） 形式，不得裸英文）: {q[:50]!r}")
            continue
        gloss = rest[1:rest.find('）')] if '）' in rest else rest[1:]
        gloss_cjk = len(CJK_RE.findall(gloss))
        if gloss_cjk < 4:
            errs.append(f"英文引文的中文释义为空或过短: {q[:50]!r}")
        elif len(q) >= 60 and gloss_cjk < max(6, int(len(q) * 0.2)):
            errs.append(f"英文引文的中文释义疑似未覆盖全句"
                        f"（引文 {len(q)} 字符，释义仅 {gloss_cjk} 个汉字）: {q[:50]!r}")
    return errs


def check(n: int) -> list:
    xxx = f'{n:03d}'
    path = f"study/Ra_Session_{xxx}_socratic.html"
    src_path = f"split/Ra_Session_{xxx}.md"
    errs = []
    if not os.path.exists(path):
        print(f"[{xxx}] ✗ 文件不存在: {path}")
        return [f"文件不存在: {path}"]

    with open(path, encoding='utf-8') as f:
        s = f.read()

    for needle, desc in REQUIRED:
        if needle not in s:
            errs.append(f"缺少组件: {desc} ({needle})")
    for needle, desc in FORBIDDEN:
        if needle in s:
            errs.append(f"不应出现: {desc} ({needle})")
    px_hit = PX_FONT_RE.search(s)
    if px_hit:
        errs.append(f"存在 px 字号（须 rem 化以响应站点字号缩放）: {px_hit.group(0)}")

    if f"ra-socratic-{xxx}" not in s:
        errs.append(f"localStorage key 应为 ra-socratic-{xxx}")

    # 未答之问：恰好 1 个 .qa
    un_parts = s.split('<section class="unanswered"')
    n_un = 0
    if len(un_parts) < 2:
        errs.append("缺少未答之问区块")
    else:
        n_un = un_parts[1].count('class="qa"')
        if n_un != 1:
            errs.append(f"未答之问区块应有恰好 1 个 .qa，实际 {n_un}")

    # 章节结构（先截去未答之问区块，避免污染末章计数）
    chapters = un_parts[0].split('<section class="chapter"')[1:]
    if not (MIN_CHAPTERS <= len(chapters) <= MAX_CHAPTERS):
        errs.append(f"章节数 {len(chapters)} 不在 {MIN_CHAPTERS}-{MAX_CHAPTERS} 范围内")
    total_qa = n_un
    for i, ch in enumerate(chapters, 1):
        n_qa = ch.count('class="qa"')
        n_law = ch.count('class="law"')
        n_arc = ch.count('class="arc"')
        n_en = len(EN_QUOTE_RE.findall(ch))
        total_qa += n_qa
        if n_qa < 3:
            errs.append(f"第 {i} 节仅 {n_qa} 个问答，要求 ≥3")
        if n_law != 1:
            errs.append(f"第 {i} 节律卡数 {n_law}，要求恰好 1")
        if n_arc != 1:
            errs.append(f"第 {i} 节转场 .arc 数 {n_arc}，要求恰好 1")
        if n_en < 1:
            errs.append(f"第 {i} 节缺少 <b class=\"en\"> 英文引文（每节 ≥1）")
    answered = total_qa - n_un
    if not (MIN_ANSWERED <= answered <= MAX_ANSWERED):
        errs.append(f"已答问答 {answered} 个，不在 {MIN_ANSWERED}-{MAX_ANSWERED} 范围内")

    n_fn = s.count('class="fn"')
    if n_fn < MIN_FRAMENOTES:
        errs.append(f"framenote 仅 {n_fn} 处，要求 ≥{MIN_FRAMENOTES}")

    # 英文引文忠实性
    n_quotes = len(EN_QUOTE_RE.findall(s))
    if not os.path.exists(src_path):
        errs.append(f"源文件不存在，无法核验引文: {src_path}")
    else:
        src = english_text(src_path)
        for e in verify_quotes(s, src):
            errs.append(e)

    kb = len(s.encode('utf-8')) / 1024
    if kb < MIN_KB:
        errs.append(f"篇幅过短（{kb:.0f} KB < {MIN_KB} KB）")

    if not errs:
        print(f"[{xxx}] ✓ {path} ({kb:.0f} KB, 章节 {len(chapters)}, 已答 {answered}+未答 {n_un}, "
              f"引文 {n_quotes} 全部逐字核验通过, framenote {n_fn})")
    else:
        print(f"[{xxx}] ✗ {path}")
        for e in errs:
            print(f"   - {e}")
    return errs


def parse_args(argv: list) -> list:
    ns = []
    for a in argv:
        m = re.fullmatch(r'(\d+)-(\d+)', a)
        if m:
            ns.extend(range(int(m.group(1)), int(m.group(2)) + 1))
        else:
            ns.append(int(a))
    return ns


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    failed = False
    for n in parse_args(sys.argv[1:]):
        if check(n):
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
