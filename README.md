# clean-report

> **v1.0.0** · Minimalist, big-tech editorial PDF reports, technical guides & 1-page executive summaries — **Typst Native** AI Agent Skill.

受前沿 AI 研究院（如 Anthropic）官方研报与信息设计第一性原理启发：**三层解耦（设计参考 / 离线 Typst 设计系统包 / 确定性渲染与可选审计底座）**。v1.0.0 已从 Headless Chrome + Good Rag JS 重构为 **Typst 原生排版引擎**：编译耗时降至 **~200 ms**、真实 9 页研报 PDF 体积缩减 **65%**（`1.8 MB → 651 KB`），并消除中英代码混排下的缩边与手风琴跳变。

## 目录结构

```text
clean-report/
├── SKILL.md                               # 运行时：正向原则、API 契约与四步工作流
├── packages/local/clean-report/1.0.0/
│   ├── typst.toml                         # 离线 Typst 包清单 (compiler >= 0.15.0)
│   └── lib.typ                            # L1/L2 Token + 封面/图框/表格/单页简报原语
├── scripts/
│   ├── render.py                          # 安全编译 + 原生 --deps SVG 检 + 原子 PNG 预览
│   └── audit.py                           # 可选只读 PDF 文本层与布局审计模块
├── examples/
│   ├── chart.svg                          # 标准矢量 SVG 图表样例
│   ├── full.typ                           # 完整长报告最小可编译模板
│   └── summary.typ                        # 一页核心发现简报最小可编译模板
├── DESIGN.md                              # 开发期：标杆基准、迁移实测与工程避坑档案
├── README.md
└── VERSION                                # 1.0.0
```

## 环境要求

- **Typst `>= 0.15.0`**（开发与回归验证版本：`0.15.1`）
- **Python `>= 3.10`**（核心渲染 **零必填第三方依赖**，且不会隐式联网下载包）
- *可选审计依赖*（启用 `--preview` 时的 PDF 文本层与几何审计）：
  ```bash
  pip install pypdfium2 pdfminer.six
  ```

## 核心特性

- **原生全局优化断行**：`linebreaks: "optimized"`、`cjk-latin-spacing: auto`、`features: (chws: 1)`、`justification-limits` 防拉缝两端对齐，以及 `#qty(value, unit)` 显式数量防拆。
- **零污染长代码语义折行**：长度 `> 18` 的行内 `` `code` `` 统一渲染为连续的原子 `box()` 片段，在 `::`、`.`、`/`、`=`、`(` 与长段 `_` 后安全折行（避开连字符 `-`），两端对齐下内部零拉伸，PDF 复制粘贴 **零 `\u200b`、零 `\ufffe`**。
- **单页硬约束与表格契约**：`mode: "summary"` 内置编译期页数断言（超 1 页即报错）；`#editorial-table` 校验证列数整除并支持无表头与 `breakable: true` 长表。
- **安全文件操作**：拒绝 `.pdf` 覆盖源文件或非 `.pdf` 路径；预览图先导出至临时目录再原子发布，绝不误删非本工具生成的 `page_*.png`；通过 Typst 原生 `--deps --deps-format json` 精准检查实际加载的 SVG 资产。

## 安装与跨机同步

### 1. 安装 `typst` CLI

- **macOS**：`brew install typst`
- **Windows**：`winget install Typst.Typst`（或 `scoop install typst`）
- **Linux**：`cargo install --locked typst-cli`

### 2. 注册到 Agent Skill

- **macOS / Linux**：
  ```bash
  git clone git@github.com:dengshu2/clean-report.git ~/code/clean-report
  ln -s ~/code/clean-report ~/.gemini/config/skills/clean-report
  ```
- **Windows**：在 `~/.gemini/config/skills.json` 中显式注册父目录（Antigravity 在 Windows 上不加载目录联接 Junction）：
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

### 3. 安装跨端开源字体

- **macOS**：
  ```bash
  brew install --cask font-source-han-serif-vf font-harmonyos-sans font-harmonyos-sans-sc font-ibm-plex-mono
  ```
- **Windows**（选中字体文件 → 右键「为所有用户安装」）：
  - **思源宋体（正文中文，必须使用静态 OTF）**：从 [source-han-serif OTF/SimplifiedChinese](https://github.com/adobe-fonts/source-han-serif/tree/release/OTF/SimplifiedChinese) 下载安装 [`Regular`](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/OTF/SimplifiedChinese/SourceHanSerifSC-Regular.otf)、[`Medium`](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/OTF/SimplifiedChinese/SourceHanSerifSC-Medium.otf)、[`SemiBold`](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/OTF/SimplifiedChinese/SourceHanSerifSC-SemiBold.otf)、[`Bold`](https://raw.githubusercontent.com/adobe-fonts/source-han-serif/release/OTF/SimplifiedChinese/SourceHanSerifSC-Bold.otf)（或完整包 [`09_SourceHanSerifSC.zip`](https://github.com/adobe-fonts/source-han-serif/releases/latest)）。
    > **注意**：Typst 0.15 在 Windows 下对 `SourceHanSerifSC-VF.ttf` 存在已知渲染缺陷（正文中文会变成方块）。若此前因 v0.x 安装过 `SourceHanSerifSC-VF.ttf`，请先将其卸载再安装静态 OTF。
  - **鸿蒙黑体（图表/表格/页脚）**：[HarmonyOS-Sans.zip](https://developer.huawei.com/images/download/next/HarmonyOS-Sans.zip)（同时安装 `HarmonyOS_Sans/` 与 `HarmonyOS_SansSC/`）
  - **IBM Plex Mono（代码/公式）**：[ibm-plex-mono.zip](https://github.com/IBM/plex/releases/download/%40ibm%2Fplex-mono%402.5.0/ibm-plex-mono.zip)

> **跨平台西文说明**：双端共享主要中文字体与设计 Token；macOS 正文西文优先使用系统内置 **`Charter`**，Windows / Linux 自动回退至 Typst 内置开源 **`Libertinus Serif`**（均为齐线数字，但逐行断行可能存在细微差异）。

## 命令行单独使用

```bash
# 编译示例长报告并导出预览 PNG + 可选 PDF 审计（Windows 可用 python）
python3 scripts/render.py examples/full.typ -o /tmp/full.pdf --preview

# 编译一页摘要示例（自动校验恰好 1 页）
python3 scripts/render.py examples/summary.typ -o /tmp/summary.pdf --preview
```

> 若手动直接调用 `typst compile`，需附带 `--package-path <clean-report>/packages`。
