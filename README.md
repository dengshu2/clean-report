# clean-report

> **v0.5.1** · Minimalist, big-tech editorial PDF reports, technical guides & 1-page executive summaries as an AI Agent Skill.

受前沿 AI 研究院（如 Anthropic）官方研报与信息设计第一性原理启发：**三层解耦（设计参考 / 极简 Token 基元 / 确定性渲染底座）**——把审美呼吸感与排版自由交还给越来越强的模型，用正向原则与轻量物理底座稳住下限、释放上限。

## 架构与设计理念

- **开发期标杆与运行时解耦**：原版参考链接、实测留白密度与消融实验避坑记录统一收进 [`DESIGN.md`](DESIGN.md)（仅在迭代优化 Skill 本身时参考；日常生成 PDF 只加载 `SKILL.md`、`styles/report.css` 与 `scripts/render.py`）。
- **Token 化极简原语（`styles/report.css`）**：从 671 行瘦身至精炼的 L1/L2 语义变量 + 少量高质感原语（暖石封面、`5.15in` 单栏窄正文、`.callout` 引用/提示框、`6.72in` 全宽双层衬垫图框、细线表与 `.table-block` / `.wide-col` / `.compact` 附录修饰、公式条及 1 页精简版骨架）；换主题只需覆写 3 个 `--accent*` 变量。
- **零依赖诊断、自动断行与文本层烟测（`scripts/render.py`）**：仅依赖 Python 3 标准库 + 本机 Chrome / Edge（推荐 Chromium 131+）。渲染前默认在临时 HTML 副本上自动执行数字/单位与中文序数防拆绑定（`&nbsp;` / `.nowrap`）及内置 [Good Rag](https://github.com/jeanxcrj/good-rag)（MIT License）整段断行引擎，不污染源 HTML（可通过 `--no-good-rag` 关闭）。`--preview` 在导出逐页 PNG 的同时报告每页字数、稀疏页告警、PDF `\ufffe` 文本层完整性告警、只读排版审计（`BAD_RAG` / `WIDOW` / `SPLIT_UNIT`）与只读几何对齐审计（`TABLE_MISALIGN` / `CALLOUT_MISALIGN`；可选依赖 `uv` 或 `pypdfium2` + `pillow`）。
- **双端统一的开源字体栈**：**思源宋体可变版（`Source Han Serif SC VF`）**（正文衬线，开启等高齐线数字）+ **鸿蒙黑体（`HarmonyOS Sans` + `HarmonyOS Sans SC`）**（图表/表格/页脚无衬线）+ **`IBM Plex Mono`**（代码/路径/公式等宽），未安装时自动平滑回退至系统字体。

## 目录结构

```text
clean-report/
├── SKILL.md           # 运行时：正向引导原则与轻量四步工作流
├── styles/report.css  # 运行时：L1/L2 设计 Token + 极简原子样式
├── scripts/
│   ├── render.py              # 运行时：渲染管线（单位绑定 + Good Rag + 预览审计）
│   └── vendor/
│       └── goodrag-engine.mjs # 上游 MIT 纯引擎（jeanxcrj/good-rag，不改源码）
├── DESIGN.md                  # 开发期：原版标杆链接、留白基准与工程避坑档案
├── README.md
└── VERSION                    # 0.5.1
```

## 安装与跨机同步

### 1. 克隆并注册到 Agent Skill

**macOS / Linux**：克隆后用符号链接挂载即可。

```bash
git clone git@github.com:dengshu2/clean-report.git ~/code/clean-report

# Antigravity
ln -s ~/code/clean-report ~/.gemini/config/skills/clean-report

# Claude Code / 通用 Agent（可选）
ln -s ~/code/clean-report ~/.claude/skills/clean-report
```

**Windows**：Antigravity 在 Windows 上不会加载通过 Junction（目录联接）挂载的 Skill，推荐使用 `~/.gemini/config/skills.json` 显式注册本地仓库（保留代码在常用工作目录，方便双端 `git pull` / `push`）：

```json
{
  "entries": [
    {
      "path": "~/code",
      "include_only": ["clean-report"]
    }
  ]
}
```

> **注意**：`path` 必须填仓库的**父目录**（Antigravity 会扫描该目录下的一层子目录并用 `include_only` 匹配目录名），不要直接填成 `~/code/clean-report`。如仅在本机使用、不想维护 `skills.json`，也可直接将仓库克隆为实体目录：`~/.gemini/config/skills/clean-report`。

### 2. 安装跨端统一字体（推荐，一次安装双端 1:1 对齐）

- **macOS**：
  ```bash
  brew install --cask font-source-han-serif-vf font-harmonyos-sans font-harmonyos-sans-sc font-ibm-plex-mono
  ```
- **Windows**（下载后选中字体文件，**右键「为所有用户安装」**——不要仅手动复制到 `%LOCALAPPDATA%\Microsoft\Windows\Fonts`，不写注册表不会生效；「为所有用户安装」对无头 Chrome 最稳）：
  - **思源宋体 VF（衬线正文）**：[SourceHanSerifSC-VF.ttf](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/Variable/TTF/SourceHanSerifSC-VF.ttf)
  - **鸿蒙黑体（无衬线图表/表格/页脚）**：[HarmonyOS-Sans.zip](https://developer.huawei.com/images/download/next/HarmonyOS-Sans.zip)（解压后建议同时安装 `HarmonyOS_Sans/` 西文原版与 `HarmonyOS_SansSC/` 简体中文版内的 `.ttf`，西文优先字偶距更舒展）
  - **IBM Plex Mono（等宽代码/路径）**：[ibm-plex-mono.zip](https://github.com/IBM/plex/releases/download/%40ibm%2Fplex-mono%402.5.0/ibm-plex-mono.zip)（解压后进入 `fonts/complete/otf/` 或 `ttf/` 安装常用字重）

## 命令行单独使用

```bash
# 渲染 HTML 为 PDF 并导出每页预览 PNG（默认启用单位绑定 + Good Rag + 排版审计；Windows 可用 python）
python3 scripts/render.py report.html -o report.pdf --preview

# 跳过 Good Rag 整段断行注入（保留数字/单位防拆）
python3 scripts/render.py report.html -o report.pdf --no-good-rag --preview
```

## 致谢

- 整段断行引擎内置自 **[Good Rag](https://github.com/jeanxcrj/good-rag)**（作者 Jean Chen，MIT License）。
