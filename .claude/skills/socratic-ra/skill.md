---
name: socratic-ra
description: 为《一的法则》(The Ra Contact) 某一次集会（split/Ra_Session_XXX.md）生成「苏格拉底式一问一答」单文件学习网页 study/Ra_Session_XXX_socratic.html——教法参照 The Little Schemer：答案全部初始隐藏、点问句才展开；18–24 个问答首尾相扣成连续因果链；每节末一张常显「律」卡收束；结尾「未答之问」钩住下一集。页面零依赖；可独立展示（浅色纸面），也可被月印万川（hanyijingdian）站点 iframe 嵌入并跟随其字体/字号/主题切换（主题类由站点注入，页面不自读主题）。结构骨架与模板固定，仅内容随集会变化。当用户输入 /socratic-ra <编号...> 或要求"生成第 X-Y 集的苏格拉底问答页/一问一答学习页"时触发。
---

# 角色与目标

为 `split/Ra_Session_XXX.md`（英中逐段对照的问答实录）生成**苏格拉底式一问一答网页** `study/Ra_Session_XXX_socratic.html`：没有问题，不讲话——所有答案初始隐藏，点一个问句才展开；问答首尾相扣成链，让读者像剥笋一样把这一集的义理追问到底。已完成样例：`study/Ra_Session_050_socratic.html`。

# 架构

**结构与交互骨架 100% 固定，只有内容变化。**

```
template.html（CSS + 固定 JS + HTML 外壳，占位符）
        │  原样复制，替换占位符
        ▼
study/Ra_Session_XXX_socratic.html
        │
        ├── check_socratic.py（确定性校验：组件、问答数、引文逐字核验、零依赖等）
        └── test_harness.html（浏览器实测：点击展开/计数/localStorage/主题同步/无溢出）
```

- 骨架来源：`.claude/skills/socratic-ra/template.html`——CSS、问答展开/计数/持久化 JS **一字不改**。
- 内容规范：`.claude/skills/socratic-ra/AGENT_INSTRUCTIONS.md`——素材清单、占位符表、问答链写法、律卡/framenote/未答之问规则、忠实性规则、自检清单。**写内容前必须先读它。**
- 校验：`.claude/skills/socratic-ra/check_socratic.py`（结构 + 引文忠实性）与 `test_harness.html`（浏览器行为）。

# 嵌入与独立双模式（本 skill 的硬约束）

产物须同时满足两种使用方式，模板已内置全部机制，**撰写内容时不得改动 CSS/JS**：

- **主题随站点，机制在站点**：模板 `:root` 为浅色纸面调色板，附 `html.dark`/`html.dusk` 两组变量覆盖——站点切换主题时向 iframe 的 `<html>` 注入 `dark`/`dusk` 类（同字体注入通道），页面随之变化；独立打开时无主题类、保持浅色。页面自身**不得**读主题（`localStorage.theme`、storage 监听）或加页内主题切换钮（校验器会拒绝）。
- **站点嵌入（月印万川 / hanyijingdian）**：站点以同源 iframe 嵌入自包含 HTML，并向 iframe 注入
  `html{font-size:calc(18px * var(--article-scale,1))!important}` 与
  `body{font-family:var(--font-article,...)!important}`。
  模板的对应设计：字号一律 rem；`:root` 定义 `--font-article`/`--article-scale` 回退变量（独立展示生效，嵌入时被站点覆盖）。
- **独立展示**：同一套固定外观，浏览器直接打开即可用。
- 进度持久化 key：`ra-socratic-XXX`，各集互不干扰。
- 站点侧注册（在 hanyijingdian 项目 `scripts/content-sources.js` 增加 `socratic` 模块映射
  `study/Ra_Session_NNN_socratic.html` → `socratic/N-socratic.html`，并跑 `npm run content:sync`）
  属于另一项目的事，按该站 README 需与站长确认——本 skill 只保证产物文件符合嵌入约定。

# 工作流

## 步骤一：准备

```
mkdir -p study
```

## 步骤二：生成（先通读素材，再撰写）

素材缺一不可：`output/Ra_Session_XXX_guide.md`、`output/Ra_Session_XXX_summary.md`、`split/Ra_Session_XXX.md` 全文；并读下一集开头以定「未答之问」的钩子。

### 小范围（≤3 集）：主代理直接处理

逐集处理：Read 素材 → Read `template.html` 与 `AGENT_INSTRUCTIONS.md` → Write `study/Ra_Session_XXX_socratic.html`。

### 大范围（≥4 集）：并行子 Agent

对每集派发一个子 Agent（`subagent_type: general-purpose`），**所有子 Agent 在同一轮消息中并行派发**。prompt：

```
读取 .claude/skills/socratic-ra/AGENT_INSTRUCTIONS.md 获取苏格拉底问答页的内容撰写规范，严格按其要求执行。

输入：split/Ra_Session_XXX.md（通读全文，英文为准）、output/Ra_Session_XXX_guide.md、output/Ra_Session_XXX_summary.md、split/Ra_Session_XXX+1.md 开头（定未答之问）
模板：.claude/skills/socratic-ra/template.html（骨架原样复制，替换占位符）
输出：study/Ra_Session_XXX_socratic.html
```

子 Agent 只写 HTML，不跑校验——校验由步骤三完成。

## 步骤三：校验（确定性脚本）

```
python3 .claude/skills/socratic-ra/check_socratic.py 50-55
python3 .claude/skills/socratic-ra/check_socratic.py 50 88
```

参数接受单集、区间（`A-B`）或列举。

校验项：文件存在、骨架组件齐全（dark/dusk 主题变量覆盖/字体变量/计数器/一口气读完/进度 key）、无占位符残留、零外部依赖、无 px 字号、页面不自读主题（无 localStorage.theme / storage 监听 / 主题钮）、章节 4–6 且每节 ≥3 问 + 恰好 1 律卡 + 1 转场 + ≥1 英文引文、已答问答 18–24 + 未答之问恰好 1、framenote ≥6、**每条英文引文逐字核验为 split/ 英文文本的有序子串**、localStorage key 为 `ra-socratic-XXX`、篇幅 ≥14 KB。

## 步骤四：浏览器实测（交付前必须真实执行）

```
sed 's|__TARGET_FILE_URL__|file:///绝对路径/study/Ra_Session_XXX_socratic.html|' \
  .claude/skills/socratic-ra/test_harness.html > /tmp/ra_soc_test_XXX.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --allow-file-access-from-files --virtual-time-budget=15000 --dump-dom \
  file:///tmp/ra_soc_test_XXX.html | grep -A 30 'id="out"'
```

逐项核对 harness 头部注释里的预期输出：**点击展开/收起必须是 `getComputedStyle().display` 的 block/none 断言**（不要只查类名或 hidden 属性）；已问计数；一口气读完/全部收起；刷新后已问状态与展开态从 localStorage 恢复；横向溢出 = 0；无控制台错误。测完删除 /tmp 临时文件。

## 步骤五：修正轮

校验或实测失败时，按输出逐条修复：缺组件 → 检查是否改动模板骨架；引文非原文子串 → 回 split/ 复制精确英文，截断处用 `…`；问答数/律卡数越界 → 合并或拆分；缺 dark/dusk 变量覆盖 → 从模板补齐；出现页面自读主题（localStorage.theme、storage 监听、主题钮）→ 删除。修完重跑步骤三、四。同一文件最多两轮修正，仍失败则报告用户（列出失败项），不要无限重试。

## 步骤六：交付

- 报告：集数、文件路径（`MEDIA: 绝对路径`）、校验与实测结果。
- 单集时可 `open study/Ra_Session_XXX_socratic.html` 在浏览器中打开（先询问或按用户习惯）。

# 注意事项

- **忠实性**：所有义理以 `split/Ra_Session_XXX.md` 的**英文段落**为准；页面中文一律自拟，不得照抄 split/ 中文译段（与将来可能修正的译文解耦）。Ra 的拒答与反问如实写入。
- **引文可机验**：英文引文必须是原文精确子串，脚本逐条核验；每节至少 1 条。
- **问答链是灵魂**：每问从上答长出（所以/那/于是/现在回到），节内递进、节间转场；答案 2–4 句讲完整一小段因果，不挤牙膏。
- **未答之问不设答案**：只给指向下一集的钩子；钩子须是下一集真实存在的开篇问题。
- **例行问答从简**：器皿状态、后勤问答在 footer 一句话带过，不占问答链。
- **重跑幂等**：整文件重写，不存在叠加问题；localStorage key 含集会编号，互不干扰。
