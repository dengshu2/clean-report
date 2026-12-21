# clean-report

> **v0.2.3** · Minimalist, big-tech editorial PDF research reports & 1-page executive summaries as an AI Agent Skill.

受前沿 AI 研究院（如 Anthropic）官方研报与四大信息设计经典原则（Tufte 数据墨水比、Minto 结论先行、Bringhurst/Butterick 版式呼吸感、Zinsser 清晰无黑话写作）启发：**文字是文字，图表是图表**——不做花哨的深色封面与 KPI 卡片堆砌，也不靠僵硬模板限制大模型发挥，只提供克制的视觉底座与核心方向。

## 设计原则（最小引入）

- **轻量架构**：不需要 LaTeX、Quarto 或 WeasyPrint；核心渲染仅依赖 Python 3 标准库 + 本机 Chrome / Edge（推荐 Chromium 131+ 以支持页边距盒）。`--preview` 逐页巡检图导出可选依赖 `uv` 或 `pypdfium2` + `pillow`。
- **双形态覆盖**：
  - **精简版（1 页核心发现）**：左文右图非对称一页纸，适合老板与团队快速扫读；
  - **详版（多页深度研报）**：暖石极简封面（单列纵向元信息）+ `5.35in` 居中窄栏正文 + `6.84in` 宽栏双层暖框矢量图表 + `.wide-col` 附录查表区 + 结尾口径边界说明。
- **双端统一的开源字体栈**：优先采用免费开源、气质轻盈且跨平台一致的组合——**思源宋体可变版（`Source Han Serif SC VF`）**（正文衬线，开启等高齐线数字 `lining-nums tabular-nums`）+ **鸿蒙黑体（`HarmonyOS Sans` + `HarmonyOS Sans SC`）**（西文原版优先字偶距更舒展，用于图表/表格/眉标/页脚无衬线）+ **`IBM Plex Mono`**（行内代码与路径等宽）；未安装时自动平滑回退至 `Noto Sans SC` / `PingFang SC` / `SF Mono` / `Cascadia Mono` / `Microsoft YaHei`。
- **图表统一而不设限**：只约束视觉语法（暖灰细线、克制基线、单主色、直接标注），由模型按数据核心张力直接生成最贴切的矢量 SVG，不维护笨重的内置图表引擎。

## 目录结构

```text
clean-report/
├── SKILL.md           # Agent 审美宪章与四步工作流
├── styles/report.css  # 唯一核心样式表（双形态 + 字体与分页基线）
├── scripts/render.py  # 跨平台 Chrome/Edge PDF 渲染 + 预览图导出
├── README.md
└── VERSION            # 0.2.3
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
# 渲染 HTML 为 PDF 并导出每页预览 PNG（自动清理旧预览图；Windows 可用 python）
python3 scripts/render.py report.html -o report.pdf --preview
```
