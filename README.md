# clean-report

> **v0.2.1** · Minimalist, big-tech editorial PDF research reports & 1-page executive summaries as an AI Agent Skill.

受前沿 AI 研究院（如 Anthropic）官方研报与四大信息设计经典原则（Tufte 数据墨水比、Minto 结论先行、Bringhurst/Butterick 版式呼吸感、Zinsser 清晰无黑话写作）启发：**文字是文字，图表是图表**——不做花哨的深色封面与 KPI 卡片堆砌，也不靠僵硬模板限制大模型发挥，只提供克制的视觉底座与核心方向。

## 设计原则（最小引入）

- **轻量架构**：不需要 LaTeX、Quarto 或 WeasyPrint；核心渲染仅依赖 Python 3 标准库 + 本机 Chrome / Edge（推荐 Chromium 131+ 以支持页边距盒）。`--preview` 逐页巡检图导出可选依赖 `uv` 或 `pypdfium2` + `pillow`。
- **双形态覆盖**：
  - **精简版（1 页核心发现）**：左文右图非对称一页纸，适合老板与团队快速扫读；
  - **详版（多页深度研报）**：暖石极简封面（单列纵向元信息）+ `5.35in` 居中窄栏正文 + `6.84in` 宽栏双层暖框矢量图表 + `.wide-col` 附录查表区 + 结尾口径边界说明。
- **协调的中英衬线排版**：优先采用免费开源的 **思源宋体可变字重（`Source Han Serif SC VF`）**，开启等高齐线数字（`lining-nums tabular-nums`），未安装时自动回退至 `Noto Serif CJK SC` / `Charter` + `Songti SC`。
- **图表统一而不设限**：只约束视觉语言（暖灰网格、L 轴、单主色、直接标注），由模型按数据形态直接生成最贴切的矢量 SVG，不维护笨重的内置图表引擎。

## 目录结构

```text
clean-report/
├── SKILL.md           # Agent 审美宪章与四步工作流
├── styles/report.css  # 唯一核心样式表（双形态 + 字体与分页基线）
├── scripts/render.py  # 跨平台 Chrome/Edge PDF 渲染 + 预览图导出
├── README.md
└── VERSION            # 0.2.1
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
      "path": "~/Documents/cowork",
      "include_only": ["clean-report"]
    }
  ]
}
```

> 如仅在本机使用、不想维护 `skills.json`，也可直接将仓库克隆为实体目录：`~/.gemini/config/skills/clean-report`。

### 2. 安装思源宋体（推荐，一次安装永久生效）

- **macOS**：
  ```bash
  brew install --cask font-source-han-serif-vf
  ```
- **Windows**：从 Adobe 官方仓库下载单文件可变字体 [SourceHanSerifSC-VF.ttf](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/Variable/TTF/SourceHanSerifSC-VF.ttf)，右键「安装」（或注册至 `%LOCALAPPDATA%\Microsoft\Windows\Fonts`）。

## 命令行单独使用

```bash
# 渲染 HTML 为 PDF 并导出每页预览 PNG（自动清理旧预览图；Windows 可用 python）
python3 scripts/render.py report.html -o report.pdf --preview
```
