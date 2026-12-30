#import "@local/clean-report:1.0.0": *

#show: report.with(
  title: "clean-report v1.0.0 · 一页核心发现",
  mode: "summary",
)

#stack(
  dir: ttb,
  summary-header(
    org: "CLEAN-REPORT · 决策简报模板",
    title: [Typst 原生研报迁移摘要],
    subtitle: [编译提速 10×+ · PDF 缩减约 65% · 强制单页断言],
  ),
  v(28pt),
  summary-row(
    prose: [*去掉外部断行包袱。* 移除 Headless Chrome 与 1,661 行 Good Rag JS 后，全文回归 Typst 原生全局断行与西文衬线配对，不再出现段落缩边与宽窄手风琴跳变。],
    card-title: "编译速度对比（秒，越低越快）",
    card-note: "同一份 9 页图文混排研报，仅供参考。",
    image("chart.svg", width: 100%),
  ),
  v(28pt),
  summary-row(
    prose: [*结构级稳健交付。* 表格标题/表头/表注宽度统一耦合；长行内代码在安全分隔符处折行且复制零污染；`mode: "summary"` 内置页数断言，超出一页立即报错提醒压缩内容。],
    card-title: "单页简报排版预算建议",
    card-note: "建议 2–3 行卡片、每行 70–110 中文字、横向 SVG。",
    image("chart.svg", width: 100%),
  ),
  v(1fr),
  summary-footer(
    left: "clean-report v1.0.0 · Typst Native",
    right: "示例模板",
  ),
)
