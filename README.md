# paper-fact-lock

![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20(Stdlib%20Only)-3776AB?logo=python&logoColor=white)
![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Codex%20%7C%20Claude%20Code-0F766E)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

**`paper-fact-lock`** 是一个面向科研论文（LaTeX）投稿前核查的 **Agent Skill（智能体技能包）**。它通过「Phase 1：确定性全量扫描 + 四层实验真值下钻 + `Data <-> TeX` 双向断言脚本 + 灰区口径锁定 + `Stop` 生命周期钩子」结合「Phase 2：禁用本技能的跨家族双模型零上下文盲审 + 漏检根因反思（最多 2 轮有界修复）」，将论文正文、表格、配图、数学公式与底层实验数据及源码严格绑定，**终结「单模型自审盲区」与「检查—修改—再出新错」的无限循环**。

---

## 目录

- [1. 为什么传统的「让 AI 反复检查论文」永远改不完？](#1-为什么传统的让-ai-反复检查论文永远改不完)
- [2. 核心设计边界（做什么 / 不做什么）](#2-核心设计边界做什么--不做什么)
- [3. 两阶段收敛与反思协议](#3-两阶段收敛与反思协议)
  - [Step 1：确定性全量定量清单提取（零漏检）](#step-1确定性全量定量清单提取零漏检)
  - [Step 2：四层真值溯源（Four-Layer Ground-Truth Tracing）](#step-2四层真值溯源four-layer-ground-truth-tracing)
  - [Step 3：构建双向断言脚本 `verify_claims.py`](#step-3构建双向断言脚本-verify_claimspy)
  - [Step 4：三桶分流（Three-Bucket Triage）与灰区锁定](#step-4三桶分流three-bucket-triage与灰区锁定)
  - [Step 5：零心算修补与 `Stop` Hook 防回退封存](#step-5零心算修补与-stop-hook-防回退封存)
  - [Step 6（Phase 2）：跨家族双模型零上下文盲审与漏检反思闭环](#step-6phase-2跨家族双模型零上下文盲审与漏检反思闭环)
- [4. 仓库目录结构](#4-仓库目录结构)
- [5. 安装方法](#5-安装方法)
  - [Google Antigravity](#51-google-antigravity)
  - [OpenAI Codex CLI](#52-openai-codex-cli)
  - [Anthropic Claude Code](#53-anthropic-claude-code)
- [6. 使用指南与即用型提示词（Prompt 模板）](#6-使用指南与即用型提示词prompt-模板)
  - [场景 A：新论文项目首次建锁（先出审计报告，暂不改 `.tex`）](#场景-a新论文项目首次建锁先出审计报告暂不改-tex)
  - [场景 B：确认报告后执行零心算修改并封存](#场景-b确认报告后执行零心算修改并封存)
  - [场景 C：已封存项目的投稿前终检](#场景-c已封存项目的投稿前终检)
  - [场景 D：在终端独立调用内置脚本](#场景-d在终端独立调用内置脚本)
- [7. 自动化防回退守卫详解（`AGENTS.md` + `Stop` Hook）](#7-自动化防回退守卫详解agentsmd--stop-hook)
- [8. 推荐的投稿前协作流水线](#8-推荐的投稿前协作流水线)
- [9. 常见问题（FAQ）](#9-常见问题faq)
- [10. 开源协议](#10-开源协议)

---

## 1. 为什么传统的「让 AI 反复检查论文」永远改不完？

在实际科研写作中，如果直接把 `.tex` 源码和实验目录丢给大模型说“全文检查数据错误并修改”，往往重复五六轮仍然能不断查出问题。复盘多轮审计记录后可以发现，死循环来自四个结构性缺陷：

| 失效模式 | 具体表现 | 传统 Prompt 为什么拦不住 |
| :--- | :--- | :--- |
| **1. 抽样盲区与浅层核对** | 大模型靠注意力扫读长文档，容易漏掉散落在图注、附录或行内的区间与不等式；或只看顶层 `summary.json`，没发现底层轨迹归档或源码分支条件与正文公式不一致。 | 纯阅读没有确定性清单，每轮新会话抽查到的段落不同，导致问题像挤牙膏一样逐轮冒出。 |
| **2. 手算补丁引入新错（约占后期错误的 40%+）** | 修复某处表述时，AI 直接在对话里心算新的百分比、差值、二次四舍五入（如 `9.246% -> 9.25% -> 9.3%`，正确保留一位应为 `9.2%`）或写反不等号，修好旧错的同时埋入新错。 | 修改动作没有经过 Python 脚本对原始数据的硬断言校验就直接写入了 `.tex`。 |
| **3. 跨会话“灰区”反复横跳** | 对 `.xx5` 舍入惯例、多因素共变基线的归因措辞、样本外适用范围等没有唯一标准答案的“灰区”，新开的盲测会话会在两种合理写法之间来回推翻上一轮的决定。 | 缺少持久化的已裁定口径账本（`Locked Decisions`），每次新开对话都丢失历史共识。 |
| **4. “检察官心态”阈值滑坡** | 当真正的硬性数据错误修完后，开放式的“找问题”指令会迫使模型不断降低报错标准，开始挑剔完全合格的学术表述，引发无休止的同义改写。 | 缺少客观的停机准则（Stop-Condition）与问题分级制度。 |

`paper-fact-lock` 用工程化约束逐一消除了上述四类根源。

---

## 2. 核心设计边界（做什么 / 不做什么）

为了防止改文风时污染已核实的数字，本技能实行严格的职责隔离：

- **严格覆盖（本技能负责）**：
  1. 正文、表格、图注、嵌入配图中的所有数值、百分比、区间、均值/中位数/分位数与实验真实结果的一致性；
  2. 正文与图表之间、主文与补充材料（Supplementary）之间的交叉引用与数值一致性；
  3. 正文数学公式、算法伪代码、超参数表、计时口径与冻结实验源码（`*.py` 等）的严格对应；
  4. 研究结论、因果归因、显著性/鲁棒性声明是否被实验数据充分支撑（有无反例或混杂因素越界）。
- **显式排除（交由独立环节处理）**：
  - **不检查**“代码工程味语言 vs 学术英语文风”（请使用专门的论文润色技能处理）；
  - **不检查**外部参考文献元数据真伪（DOI、卷期页码、出版商地点等，请使用专门的引文核验工具处理）。

> **为什么要拆开？** 当模型在同一轮任务里既要“润色整段英文句式”又要“修数据”时，重写句子的过程极易顺手改掉限定词、不等号方向或有效数字。物理隔离后，即便后续润色环节不小心改坏了数字，本技能安装的 `Stop` Hook 也会在回合结束瞬间拦截报错。

---

## 3. 两阶段收敛与反思协议

```mermaid
flowchart TD
    A["Step 1: 确定性全量扫描<br/>scan_tex_numbers.py 提取全部表格与定量行"] --> B["Step 2: 四层真值溯源<br/>Layer 1 汇总 -> Layer 2 明细 -> Layer 3 原始轨迹 -> Layer 4 冻结源码"]
    B --> C["Step 3: 双向断言脚本 verify_claims.py<br/>正向重算原始数据 + 反向解析锁定 .tex 全量数字"]
    C --> D["Step 4: 三桶分流与口径过滤<br/>Bucket A 硬错误必改 | Bucket B 灰区校准一次并锁定 | Bucket C 已锁跳过"]
    D --> E["Step 5: 零心算修补与防回退封存<br/>先过 Python 断言再改 .tex -> 编译 PDF -> 部署 AGENTS.md 与 Stop Hook"]
    E --> F["Step 6.1–6.2: 禁用本技能的双模型零上下文盲审<br/>从 Codex Astra / Claude Opus / Gemini Neon·Carbon 中取二异构独立重审"]
    F --> G{"Step 6.3: 底层数据仲裁<br/>是否存在真漏检？"}
    G -- "否（全为误报/已锁灰区）" --> H["Step 6.3(i): 确认通过并停机<br/>会话中逐条列出否决理由"]
    G -- "是（发现 Phase 1 漏检）" --> I["Step 6.3(ii): 漏检根因反思<br/>记入 references/miss_reflections.md + 拟定 SKILL.md 补丁提案"]
    I --> J{"Step 6.4: 零心算修复至 PASS<br/>已重复修复 2 次？"}
    J -- "否（第 1 次修复后）" --> F
    J -- "是（达 2 次上限）" --> K["封顶停机<br/>汇总修复项、否决项与 SKILL.md 通用补丁提案待用户确认"]
```

### Step 1：确定性全量定量清单提取（零漏检）

在读取任何实验结果之前，Agent 首先调用内置脚本 [`scripts/scan_tex_numbers.py`](./scripts/scan_tex_numbers.py) 扫描主文与补充材料的所有 `.tex` 文件：
- 自动定位每一个 `\begin{tabular}...\end{tabular}` 表格块（含行号范围与有效数据行数）；
- 自动过滤注释（`%`）、导言区排版命令及纯引用标签（`\cite{}`、`\ref{}`、`\eqref{}`、图片宽度参数），提取所有包含阿拉伯数字、区间（`--`）或数学关系符（`\le`、`\ge`、`\approx` 等）的正文与图注行，输出结构化 `claim_inventory.json`。
- 同时核查画图脚本或配图图例/坐标轴标注，确保全篇定量声明无一遗漏。

### Step 2：四层真值溯源（Four-Layer Ground-Truth Tracing）

禁止假设顶层汇总表或旧画图脚本一定无错。对清单中的每一项声明，按四层结构逐级下钻核验：

1. **Layer 1 — 顶层汇总结果**（`summary.json`、汇总 `.csv`）：核对主表与附表单元格、总体提升幅度区间；
2. **Layer 2 — 单次运行明细回执**（`runs/*.json`、超参数网格日志、阶段计时器）：核对消融实验差值、参数网格被淘汰的真实原因，并严格区分「核心算法求解耗时」与「外围测试框架序列化/审计耗时」；
3. **Layer 3 — 原始算例与轨迹归档**（`.npz`、`.json.gz`、`.parquet` 等底层数据）：直接重算易受边界条件影响的统计量，重点排查：
   - 离散时间窗开闭区间（`[a, b)` vs `[a, b]`）；
   - 退化零长度路段或空集过滤条件；
   - 偶数样本中位数定义（下中位数 vs 两数均值）；
   - 空间节点去重计数 vs 事件次数计数。
4. **Layer 4 — 冻结实验源码**（`*.py` 等算法实现文件）：核对正文公式中的常数、分段插值分支、子预算比例、容差阈值、累计墙钟截止时间 vs 阶段耗时，以及严格不等号（`<` vs `<=`）。

### Step 3：构建双向断言脚本 `verify_claims.py`

基于内置模板 [`scripts/verify_claims_template.py`](./scripts/verify_claims_template.py)，在论文目录下生成该项目专属的只读核验脚本 `<paper_dir>/verify_claims.py`。每一条事实都采用**双向绑定（`Data <-> TeX`）**：

- **数据端断言（Data-Side Check）**：
  - 从 Layer 1–4 原始文件实时计算真实值，使用 `audit.close()` / `audit.ok()` 校验；
  - 内置 `rhu(val, ndigits)`（基于 `decimal.ROUND_HALF_UP` 标准四舍五入），既避免 Python 默认 `f"{val:.2f}"`（IEEE 754 银行家舍入法，四舍六入五成双）对精确 `.xx5` 中点产生误报，又能精准揪出先保留两位再保留一位导致的二次舍入错误。
- **文本端断言（TeX-Side Check）**：
  - 使用 `extract_table_body(tex, "tab:...")` 直接从 `.tex` 源码解析 Booktabs 表格行，与原始数据逐行逐列比对；
  - 使用 `audit.has_tex(...)` 锁定正文中的关键数值、区间和限定词——一旦未来有人或 AI 手动改掉 `.tex` 里的正确数字，脚本立即报错；
  - 使用 `audit.forbid_tex(...)` 建立回归黑名单，永久封杀历史上修过的错误数值或越界表述。

### Step 4：三桶分流（Three-Bucket Triage）与灰区锁定

在动笔修改任何 `.tex` 文件之前，先读取 `<paper_dir>/AGENTS.md`（若已存在），将所有候选项严格归入三个桶：

- **Bucket A — 客观硬错误（必改）**：`verify_claims.py` 断言失败、二次舍入偏差、不等号反向、公式与代码分支不符、图文标签冲突，或结论存在明确的数据反例。
- **Bucket B — 未锁定的灰区口径与混杂归因（仅校准一次并锁定）**：例如某对比基线同时放开了等待时间上限导致归因混杂、限时截断下的局部最优声明、法规抽象假设等。精准补充一次适用范围限定词（或向作者确认倾向），随后将该口径写入 `<paper_dir>/AGENTS.md` 的 `Locked Decisions`。
- **Bucket C — 已锁定的灰区与平级措辞偏好（严格跳过）**：凡是已写入 `Locked Decisions` 的口径、与全表一致的舍入惯例、或纯粹换个说法的同义改写，一律归入 Bucket C，**严禁重翻旧账**。

### Step 5：零心算修补与 `Stop` Hook 防回退封存

1. **零心算铁律（Zero Mental Math Rule）**：修改 `.tex` 时，严禁由模型心算任何新百分比、差值或上下界。必须先在 Python 中从原始数据算出结果，把数据断言与 `has_tex` 锚点双双写入 `verify_claims.py` 并运行通过，再写入 `.tex`。
2. **文—表—图同步更新**：若修改涉及指标名称、图例或数据点，同一回合内同步更新画图脚本并重新导出配图。
3. **编译与守卫封存**：确认 `verify_claims.py` 输出 `VERIFY_CLAIMS PASS`（退出码 `0`），编译生成干净无报错的 PDF，并按 [`references/stop_hook_and_rules_template.md`](./references/stop_hook_and_rules_template.md) 部署目录级 `AGENTS.md` 与工作区 `.agents/hooks.json`。

### Step 6（Phase 2）：跨家族双模型零上下文盲审与漏检反思闭环

在完整修补封存模式（或终检模式）完成 Phase 1 后，单一会话容易对自建的 `verify_claims.py` 产生锚定盲区。Phase 2 启动最多 **2 轮**有界外部盲审与自我反思：

1. **Step 6.1 — 入场门禁**：确认当前修改稿已通过完整版 `verify_claims.py`（非 `--fast`，`0 discrepancies`）且 PDF 编译零报错。
2. **Step 6.2 — 禁用本技能的双模型零上下文盲审**：
   - 从 **Codex（`gpt-6.2-astra` high）**、**Claude（`opus`，非交互 `-p` 模式）**、**Gemini（`neon` / `carbon` high，必须派生全新零历史子智能体，严禁父会话自审）** 三大模型家族中选取**两个可用且额度充足的异构模型**并行独立审查（例如本机具备 Codex 与 Gemini 额度但无 Claude 时，采用 `Codex Astra High + 全新 Gemini Carbon High 子会话`）；
   - **盲审纪律**：严禁盲审模型读取/使用 `paper-fact-lock`、严禁运行或采信 `verify_claims.py` 的 PASS 结论背书、严禁修改任何文件、严禁评价文风与文献格式；但必须读取 `<paper_dir>/AGENTS.md` 中的 `Locked Decisions` 以免重翻已定案灰区。
3. **Step 6.3 — 真值仲裁与漏检反思**：
   - **(i) 问题均不属实**：若双模型未发现真问题（所提各项均被底层数据/代码证伪、属于已锁定 Bucket C 或超出范围），确认当前论文没问题并直接结束，**在会话中逐条列出 Step 6.2 所提问题为何被否决**；
   - **(ii) 存在属实问题（Skill 漏检）**：定位 Phase 1 未能检出该问题的机制根因（如“单行多数字仅部分锚定”、“跨节复用数字时指标定义或工况错位”等），将领域无关的结构化复盘追加记入 [`references/miss_reflections.md`](./references/miss_reflections.md)，并准备 1–3 行通用 `SKILL.md` 补丁提案留待会话末尾交用户确认（不在运行中途自动篡改 `SKILL.md`，防止技能指令膨胀）。
4. **Step 6.4 — 修复至 PASS 与 2 次封顶**：按 Step 5 零心算铁律修复所有经核实的问题（同步补齐 `verify_claims.py` 双向断言），直至完整 `verify_claims.py` 重新通过。若本修复步骤**已重复执行 2 次**则立即封顶停止（汇总修复项、否决清单、反思记录及 `SKILL.md` 补丁提案）；否则返回 Step 6.1 进行第 2 次盲审验证。

---

## 4. 仓库目录结构

本仓库根目录即标准 Skill 目录，克隆后无需二次搬运子文件夹即可直接被 Agent 识别：

```text
paper-fact-lock/
├── SKILL.md                                    # 核心技能指令文件（Phase 1 五步建锁 + Phase 2 双模型盲审与反思闭环）
├── README.md                                   # 详细中文使用文档
├── LICENSE                                     # MIT 开源协议
├── .gitignore                                  # Python 缓存与运行态忽略规则
├── scripts/
│   ├── scan_tex_numbers.py                     # 全量扫描 .tex 表格、定量声明与投稿目录清洁度（--check-dir）
│   └── verify_claims_template.py               # 双向断言脚本模板（含 ROUND_HALF_UP、表格解析、正反向锚点）
└── references/
    ├── stop_hook_and_rules_template.md         # <paper_dir>/AGENTS.md 与 Antigravity Stop Hook 标准模板
    └── miss_reflections.md                     # Phase 2 盲审抓出的漏检根因账本与通用规则演进提案记录
```

**运行环境要求**：Python `3.9+`（仅使用 Python 标准库 `argparse`、`decimal`、`hashlib`、`json`、`pathlib`、`re`、`subprocess`，无需安装第三方依赖；项目中原有的实验数据读取按需复用项目自身的 `.venv`，如 `numpy` / `pandas`）。

---

## 5. 安装方法

### 5.1 Google Antigravity

- **全局安装（推荐，对所有论文仓库生效）**：

  **Windows (PowerShell)**：
  ```powershell
  git clone https://github.com/Benjamin-A-Hammond/paper-fact-lock.git "$HOME\.gemini\config\skills\paper-fact-lock"
  ```

  **macOS / Linux (Bash)**：
  ```bash
  git clone https://github.com/Benjamin-A-Hammond/paper-fact-lock.git ~/.gemini/config/skills/paper-fact-lock
  ```

- **同时使用 Codex CLI 与 Antigravity 时的单一真源配置（推荐）**：  
  在 Windows 上只需克隆一份到 `$HOME\.codex\skills\paper-fact-lock`，再把 Antigravity 全局技能目录设为指向它的目录联接（Junction），无需管理员权限即可彻底杜绝双副本版本漂移：
  ```powershell
  New-Item -ItemType Junction -Path "$HOME\.gemini\config\skills\paper-fact-lock" -Target "$HOME\.codex\skills\paper-fact-lock"
  ```

### 5.2 OpenAI Codex CLI

- **全局安装**：

  **Windows (PowerShell)**：
  ```powershell
  git clone https://github.com/Benjamin-A-Hammond/paper-fact-lock.git "$HOME\.codex\skills\paper-fact-lock"
  ```

  **macOS / Linux (Bash)**：
  ```bash
  git clone https://github.com/Benjamin-A-Hammond/paper-fact-lock.git ~/.codex/skills/paper-fact-lock
  ```

### 5.3 Anthropic Claude Code

- **全局安装**：
  ```bash
  git clone https://github.com/Benjamin-A-Hammond/paper-fact-lock.git ~/.claude/skills/paper-fact-lock
  ```

---

## 6. 使用指南与即用型提示词（Prompt 模板）

安装完成后，在对应工作区新开对话即可直接调用。以下是四个标准场景的推荐提示词：

### 场景 A：新论文项目首次建锁（先出审计报告，暂不改 `.tex`）

适用于第一次对某篇论文做全面数据与结论核查，希望先审阅问题清单、同时把双向校验脚本建好：

```text
使用 paper-fact-lock 对 <论文目录路径，如 overleaf_manuscript/> 进行事实与结论一致性核查：
1. 扫描主文与补充材料的全部表格、配图与定量声明，下钻核对原始实验结果与源码；
2. 在论文目录下生成该项目专属的 verify_claims.py；
3. 只在报告中输出 Bucket A（客观硬错误）和未锁定的 Bucket B（灰区/混杂归因），暂不修改 .tex 正文。
```

### 场景 B：确认报告后执行零心算修改并封存

审阅完场景 A 的报告、确认灰区口径后，一键完成修补、编译与防回退加锁：

```text
按刚才核查报告的结论执行 paper-fact-lock Step 5：
1. 先在 verify_claims.py 中补全所有修正值的数据断言与 TeX 正反向锚点（禁止手算数字直接写 .tex）；
2. 同步修改 .tex（及受影响的配图）并编译生成无报错的 PDF；
3. 在论文目录下写入 AGENTS.md（记录 Locked Decisions），并在工作区配置 .agents/hooks.json 的 Stop hook，确保 verify_claims.py 全部 PASS。
```

### 场景 C：已封存项目的投稿前终检

当论文已经建好 `verify_claims.py` 和 `AGENTS.md`，在提交 Overleaf / 投稿系统前做最后一次全量验证：

```text
使用 paper-fact-lock 对 <论文目录路径> 运行完整模式（非 --fast）的提交前事实与结论终检。严格遵守 AGENTS.md 中已锁定的口径，只汇报客观硬错误，不要做同义改写。
```

### 场景 D：在终端独立调用内置脚本

除了让 Agent 自动编排，你也可以随时在命令行手动运行扫描器与核验脚本：

1. **全量扫描 `.tex` 定量声明清单**：
   ```bash
   python ~/.gemini/config/skills/paper-fact-lock/scripts/scan_tex_numbers.py \
     --tex manuscript.tex supplementary.tex \
     --output claim_inventory.json
   ```
   终端输出示例：
   ```text
   Scan complete: 11 tables and 112 quantitative lines written to claim_inventory.json
   ```

2. **运行论文专属双向断言脚本**：
   ```bash
   # 完整模式（含底层轨迹重放等重度核验，适合投稿前终检）
   python verify_claims.py --json-out verify_report.json

   # 快速模式（跳过超长仿真重放，秒级核验全部表格、汇总、源码常量与正文锚点，适合日常编辑与 Hook）
   python verify_claims.py --fast
   ```
   终端输出示例：
   ```text
   VERIFY_CLAIMS PASS: 360 assertions verified, 0 discrepancies (2.14s)
   ```

---

## 7. 自动化防回退守卫详解（`AGENTS.md` + `Stop` Hook）

为什么单靠生成一份 `verify_claims.py` 还不够？因为两周后你可能新开一个对话让 AI“帮我压缩半页篇幅”或“润色一下摘要”，新对话里的 AI 可能根本不知道 `verify_claims.py` 的存在，随手删改了限定词或有效数字。

因此，`paper-fact-lock` 在 Step 5 提供双重常驻守卫（完整模板见 [`references/stop_hook_and_rules_template.md`](./references/stop_hook_and_rules_template.md)）：

1. **目录级规则 `<paper_dir>/AGENTS.md`（认知层防线，控制在 35 行以内）**
   - 声明修改 `.tex` 或画图脚本后必须运行 `verify_claims.py`；
   - 列出已拍板的 `Locked Decisions`（灰区口径白纸黑字锁定），任何新开的会话进入该目录都会自动加载，杜绝跨会话翻烧饼。

2. **工作区 `.agents/hooks.json` `Stop` 钩子（物理层防线，强制拦截）**
   - 每当 Agent 完成工具调用准备结束当前回合（`terminationReason == "NO_TOOL_CALL"`）时，系统自动触发 `stop_verify_paper.py`；
   - **SHA-256 指纹缓存设计**：脚本先计算 `manuscript.tex`、`supplementary.tex` 和 `verify_claims.py` 的 SHA-256 哈希并与 `.last_verified_sha256` 比对：
     - 若本轮未改动上述文件（如日常问答、查文献、只读审查），钩子在 **`< 10 ms` 内直接静默放行**（`{"decision": "allow"}`），零性能损耗；
     - 若本轮改动了 `.tex`，钩子自动执行 `verify_claims.py --fast`：全部通过则更新指纹并放行；一旦任何断言失败，立即返回 `{"decision": "continue", "reason": "..."}`，把具体报错行打回给 Agent，强制其在同一回合内修正后才允许停机；
     - 自动检测 `continuationActive` 标志位，防止极端情况下陷入无限重试死锁。

---

## 8. 推荐的投稿前协作流水线

将事实核查与文风润色、文献校验解耦后，推荐按以下顺序执行投稿前收尾：

1. **第一阶段：事实与结论建锁（`paper-fact-lock`）**  
   完成四层数据下钻，修复全部硬性数值/公式错误，生成 `verify_claims.py`、`AGENTS.md` 并启用 `Stop` Hook。
2. **第二阶段：参考文献元数据核验（独立工具/技能）**  
   单独核查 `.bib` 中的作者、年份、期刊名、卷期页码与 DOI，不触碰正文实验数字。
3. **第三阶段：学术语言去工程化润色（独立工具/技能）**  
   润色英文表达（把代码变量名式的生硬描述改为规范学术英语）。此时由于 **`Stop` Hook 已在后台值守**，一旦润色过程误删了某个不等号或改错了百分比，Agent 会在回合结束时被自动拦下并自行修回。
4. **第四阶段：终检打包**  
   运行一次完整模式的 `python verify_claims.py`，确认 `0 discrepancies` 后编译最终 PDF（打包上传 Overleaf 时排除 `verify_claims.py`、`AGENTS.md` 等本地辅助文件即可）。

---

## 9. 常见问题（FAQ）

**Q1：新换一篇完全不同领域的论文，`verify_claims.py` 需要我自己手写吗？**  
不需要手写。`paper-fact-lock` 提供扫描器 `scan_tex_numbers.py` 和断言基类模板 `verify_claims_template.py`；激活技能后，Agent 会自动读取你新项目的实验结果格式（JSON / CSV / NPZ / HDF5 / 源码）并为你生成适配该项目的 `verify_claims.py`。

**Q2：如果我的底层轨迹重放核验需要跑 2–3 分钟，会不会拖慢 `Stop` Hook？**  
不会。模板原生支持 `--fast` 参数：将耗时数秒以内的汇总表、单次运行 JSON、源码常量与 `.tex` 表格/锚点比对放在默认路径（通常 `1–3 秒` 跑完），将耗时的全量蒙特卡洛或轨迹重放放在 `if not fast:` 分支下。`Stop` Hook 调用 `--fast` 实现秒级守门，投稿前终检再运行不带参数的完整模式。

**Q3：如何验证 `Stop` Hook 真的在工作？**  
可以在测试对话中让 Agent 故意把 `manuscript.tex` 里某个已锁定的数字改错并要求它直接结束回合——你会看到 `Stop` Hook 自动拦截并把 `[FAIL]` 断言详情喂回给 Agent，促使其改回正确数值。

---

## 10. 开源协议

本项目基于 [MIT License](./LICENSE) 开源。欢迎自由使用、修改或集成到你的科研自动化工作流中。
