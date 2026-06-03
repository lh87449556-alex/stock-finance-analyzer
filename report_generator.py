# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path
from datetime import datetime
import matplotlib.pyplot as plt

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)


def safe(v, suffix=""):
    if v is None:
        return "未识别"
    try:
        return f"{float(v):.2f}{suffix}"
    except Exception:
        return str(v)


def create_chart(trend, title, values, filename, ylabel=""):
    path = REPORT_DIR / filename

    years = trend.get("years", [])
    if not years or not values:
        return None

    plt.figure(figsize=(7, 3.5))
    plt.plot(years, values, marker="o")
    plt.title(title)
    if ylabel:
        plt.ylabel(ylabel)
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()

    return str(path)


def cn_style():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CN",
        parent=styles["BodyText"],
        fontName="STSong-Light",
        fontSize=10,
        leading=16,
    ))
    styles.add(ParagraphStyle(
        name="CNTitle",
        parent=styles["Title"],
        fontName="STSong-Light",
        fontSize=20,
        leading=26,
    ))
    styles.add(ParagraphStyle(
        name="CNHeading",
        parent=styles["Heading2"],
        fontName="STSong-Light",
        fontSize=14,
        leading=20,
    ))
    return styles


def export_pdf_report(data):
    symbol = data.get("symbol", "UNKNOWN")
    year = data.get("requested_year", "")
    output = REPORT_DIR / f"{symbol}_{year}_财务分析报告.pdf"

    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = cn_style()
    story = []

    story.append(Paragraph(f"{symbol} {year} 财务分析报告", styles["CNTitle"]))
    story.append(Spacer(1, 12))

    analysis = data.get("analysis", {})
    story.append(Paragraph("<b>一、AI综合结论</b>", styles["CNHeading"]))
    story.append(Paragraph(analysis.get("summary", "暂无结论"), styles["CN"]))
    story.append(Spacer(1, 12))

    d = data.get("data", {})
    r = data.get("ratios", {})

    table_data = [
        ["指标", "数值"],
        ["营业收入", safe(d.get("revenue"), "亿元")],
        ["营业成本", safe(d.get("cost"), "亿元")],
        ["净利润", safe(d.get("netProfit"), "亿元")],
        ["经营现金流净额", safe(d.get("opNetCash"), "亿元")],
        ["总资产", safe(d.get("totalAsset"), "亿元")],
        ["负债合计", safe(d.get("totalDebt"), "亿元")],
        ["毛利率", safe(None if r.get("grossMargin") is None else r.get("grossMargin") * 100, "%")],
        ["净利率", safe(None if r.get("netMargin") is None else r.get("netMargin") * 100, "%")],
        ["资产负债率", safe(None if r.get("debtRatio") is None else r.get("debtRatio") * 100, "%")],
        ["流动比率", safe(r.get("currentRatio"), "倍")],
        ["净利润现金保障倍数", safe(r.get("cashProfit"), "倍")],
    ]

    t = Table(table_data, colWidths=[180, 260])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    story.append(Paragraph("<b>二、核心财务指标</b>", styles["CNHeading"]))
    story.append(t)
    story.append(Spacer(1, 16))

    trend = data.get("trend", {})

    if trend and trend.get("years"):
        story.append(Paragraph("<b>三、五年趋势图</b>", styles["CNHeading"]))

        charts = [
            ("五年营业收入趋势", "Revenue Trend", trend.get("revenue", []), f"{symbol}_revenue.png", "亿元"),
            ("五年净利润趋势", "Net Profit Trend", trend.get("net_profit", []), f"{symbol}_profit.png", "亿元"),
            ("五年资产负债率趋势", "Debt Ratio Trend", trend.get("debt_ratio", []), f"{symbol}_debt_ratio.png", "%"),
            ("五年经营现金流趋势", "Operating Cash Flow Trend", trend.get("op_cash", []), f"{symbol}_op_cash.png", "亿元"),
        ]

        for idx, (cn_title, chart_title, values, filename, ylabel) in enumerate(charts):
            chart_path = create_chart(trend, chart_title, values, filename, ylabel)
            if chart_path:
                story.append(Paragraph(f"<b>{cn_title}</b>", styles["CNHeading"]))
                story.append(Image(chart_path, width=440, height=220))
                story.append(Spacer(1, 12))

                if idx == 1:
                    story.append(PageBreak())

    story.append(Paragraph("<b>四、详细分析</b>", styles["CNHeading"]))

    for item in analysis.get("conclusions", []):
        story.append(Paragraph("• " + item, styles["CN"]))
        story.append(Spacer(1, 6))

    risks = analysis.get("risks", [])
    if risks:
        story.append(Spacer(1, 12))
        story.append(Paragraph("<b>五、风险提示</b>", styles["CNHeading"]))
        for item in risks:
            story.append(Paragraph("• " + item, styles["CN"]))
            story.append(Spacer(1, 6))

    suggestions = analysis.get("suggestions", [])
    if suggestions:
        story.append(Spacer(1, 12))
        story.append(Paragraph("<b>六、后续建议</b>", styles["CNHeading"]))
        for item in suggestions:
            story.append(Paragraph("• " + item, styles["CN"]))
            story.append(Spacer(1, 6))

    story.append(Spacer(1, 20))
    story.append(Paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["CN"]))

    doc.build(story)

    return str(output)
