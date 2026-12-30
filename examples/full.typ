#import "@local/clean-report:1.0.0": *

#show: report.with(
  title: "clean-report v1.0.0 示例报告",
  running-title: "clean-report 示例报告",
)

#cover(
  org: "CLEAN-REPORT · 排版模板演示",
  title: [Typst 原生研报 #linebreak() 最小可复现样例],
  subtitle: [演示封面、正文单栏、提示框、双层衬垫矢量图、结构化三线表、公式条与尾注的标准写法。],
  meta: (
    [*版本：*clean-report v1.0.0（Typst >= 0.15.0）],
    [*主题：*默认暖石 + 赤陶色（可通过 `accent` 参数一键换肤）],
  ),
)

== 一、核心结论

本样例展示单栏 `5.15in` 阅读栏的默认排版节奏：西文使用 `Charter`（Windows/Linux 回退至 Typst 内置 `Libertinus Serif`），中文使用思源宋体，段内行距约 18.5pt。类似 `spark.auron.decimal.arithOp.enabled` 的长配置项会按语法分隔符自动折行，而 `datafusion-ext-plans` 这类无安全断点的连字符标识符保持原子不折行。

关键数据可使用 `#qty("1,024.5", "MB")` 或常规间距写法（如第 1 阶段、峰值 #qty("1,024.5", "MB")、延迟 18 ms、预算 \$120.0），确保数字与单位在行末稳定绑定。

#callout(title: "关键结论：排版归 Typst，交付归 Python")[
  + 编译耗时约 200 ms，无需浏览器进程与外部 JS 断行脚本。
  + PDF 文本层保持零 `\u200b`、零 `\ufffe`，复制代码标识符完整无损。
]

#figure-block(
  caption: [*图 1 · 示例矢量图表。*独立的 `.svg` 文件需显式声明中文字体栈与十六进制色值，不可使用 CSS `var(--...)`。],
)[
  #image("chart.svg", width: 100%)
]

#formula[渲染总成本 = Typst 原生排版 + 独立矢量 SVG 资产]

#editorial-table(
  title: "表 1 · 引擎核心指标对照（示例）",
  note: [注：每行可用元组 `((...), (...))` 传入，也可平铺单元格；长表请显式传入 `breakable: true`。],
  wide: true,
  columns: (1.5fr, 1fr, 1fr, 1fr),
  align: (left, right, right, right),
  group-ends: (1,),
  header: ("引擎", "编译耗时", "PDF 体积", "外部依赖"),
  ([Headless Chrome (v0.5.1)], [2.4 s], [1.8 MB], [Chrome + JS]),
  ([*Typst Native (v1.0.0)*], [*0.21 s*], [*0.65 MB*], [*Typst CLI*]),
)

#end-note(title: "方法论与边界声明", wide: true)[
  *样例定位：*本文件用于验证模板渲染与跨平台回归，全部数字仅作排版示例，不代表通用基准测试结果。
]
