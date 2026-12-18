# clean-report

> **v0.1.0** · Minimalist, big-tech editorial PDF research reports & 1-page executive summaries as an AI Agent Skill.

受前沿 AI 研究院（如 Anthropic）官方研报排版逻辑启发：**文字是文字，图表是图表**——不做花哨的深色封面与 KPI 卡片堆砌，只保留克制的窄栏阅读流、统一暖框矢量图表与高信噪比信息层级。

## 设计原则（最小引入）

- **零重型依赖**：不需要 LaTeX、Quarto 或 WeasyPrint；仅需 Python 3 标准库 + 本机 Chrome / Edge（与大厂官方同源的 Skia/PDF 矢量引擎）。
- **双形态覆盖**：
  - **精简版（1 页核心发现）**：左文右图非对称一页纸，适合老板与团队快速扫读；
  - **详版（多页深度研报）**：暖石极简封面 + 5.35in 居中窄栏正文 + 6.84in 宽栏双层暖框图表 + 极简细线表 + 结尾口径边界说明。
- **中英混排零漂移**：采用免费开源的 **思源宋体可变字重（`Source Han Serif SC VF`）**，彻底消除中英基线上浮与老式数字高低错落，自动开启等高齐线数字。
- **图表强统一且省 Token**：内置零依赖 `scripts/chart.py`，只需传 JSON 数据即可生成 4 种统一皮肤的纯矢量 SVG（折线/对数折线、100% 堆叠柱、横向堆叠分布、双子图对照），支持 `--accent` 一键切换公司品牌主色。

## 目录结构

```text
clean-report/
├── SKILL.md                  # Agent 规范与四步工作流
├── styles/report.css         # 唯一核心样式表（双形态 + 字体与排版基线）
├── scripts/
│   ├── chart.py              # 零依赖纯矢量 SVG 图表生成器
│   └── render.py             # 跨平台 Chrome/Edge PDF 渲染 + 预览图导出
├── examples/sample-spec.json # 最小图表数据示例
└── VERSION                   # 0.1.0
```

## 安装与跨机同步

### 1. 克隆并链接到 Agent Skill 目录

```bash
git clone git@github.com:dengshu2/clean-report.git ~/code/clean-report

# Antigravity
ln -s ~/code/clean-report ~/.gemini/config/skills/clean-report

# Claude Code / 通用 Agent（可选）
ln -s ~/code/clean-report ~/.claude/skills/clean-report
```

### 2. 安装思源宋体（推荐，一次安装永久生效）

```bash
# macOS
brew install --cask font-source-han-serif-vf
```

*(未安装时会自动优雅回退至 `Charter` + `Songti SC`，同样保持等高数字对齐。)*

## 命令行单独使用

```bash
# 生成统一风格矢量 SVG 图表
python3 scripts/chart.py examples/sample-spec.json -o chart.svg

# 渲染 HTML 为 PDF 并导出每页预览 PNG
python3 scripts/render.py report.html -o report.pdf --preview
```
