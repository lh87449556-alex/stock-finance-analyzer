def _last(arr):
    for x in reversed(arr or []):
        if x is not None:
            return x
    return None

def _first(arr):
    for x in arr or []:
        if x is not None:
            return x
    return None

def _growth(start, end):
    if start in [None, 0] or end is None:
        return None
    return (end - start) / abs(start)

def build_analysis_text(data, ratios, trend):
    conclusions, risks, suggestions = [], [], []
    gm, nm, dr, cr, cp, c_rev = ratios.get("grossMargin"), ratios.get("netMargin"), ratios.get("debtRatio"), ratios.get("currentRatio"), ratios.get("cashProfit"), ratios.get("cashRevenue")
    if gm is not None:
        (conclusions if gm >= 0.35 else risks if gm < 0.2 else conclusions).append(f"毛利率约为 {gm*100:.2f}%，{'处于较高水平，说明产品或品牌具有较强盈利基础' if gm >= 0.35 else '偏低，需要关注成本压力或行业竞争' if gm < 0.2 else '处于中等水平'}。")
    if nm is not None:
        (conclusions if nm >= 0.05 else risks).append(f"净利率约为 {nm*100:.2f}%，{'净利润转化能力较强' if nm >= 0.15 else '盈利能力相对稳定' if nm >= 0.05 else '偏低，需要关注费用控制和利润质量'}。")
    if dr is not None:
        (conclusions if dr <= 0.7 else risks).append(f"资产负债率约为 {dr*100:.2f}%，{'整体债务压力较小，财务结构较稳健' if dr < 0.4 else '处于相对合理区间' if dr <= 0.7 else '偏高，需要重点关注偿债压力'}。")
    if cr is not None:
        (conclusions if cr >= 1 else risks).append(f"流动比率约为 {cr:.2f} 倍，{'短期偿债能力较强' if cr >= 2 else '短期偿债能力基本可接受' if cr >= 1 else '短期偿债压力较大'}。")
    if cp is not None:
        (conclusions if cp >= 1 else risks).append(f"经营现金流对净利润的覆盖倍数约为 {cp:.2f} 倍，{'利润质量较好' if cp >= 1 else '需关注利润是否充分转化为现金'}。")
    if trend and trend.get("years"):
        rg = _growth(_first(trend.get("revenue")), _last(trend.get("revenue")))
        ng = _growth(_first(trend.get("net_profit")), _last(trend.get("net_profit")))
        if rg is not None:
            (conclusions if rg >= -0.1 else risks).append(f"近五年营业收入{'整体增长约 '+format(rg*100,'.2f')+'%' if rg > 0.1 else '整体较为稳定' if rg > -0.1 else '整体下降约 '+format(abs(rg)*100,'.2f')+'%'}。")
        if ng is not None:
            (conclusions if ng >= -0.1 else risks).append(f"近五年净利润{'整体增长约 '+format(ng*100,'.2f')+'%' if ng > 0.1 else '整体较为稳定' if ng > -0.1 else '整体下降约 '+format(abs(ng)*100,'.2f')+'%'}。")
    suggestions.append("建议进一步结合同行对比、估值水平、行业竞争格局判断投资价值。" if not risks else "建议进一步查看费用率、现金流、资产负债率和同行差距，判断风险来源。")
    return {"summary": "；".join(conclusions[:3]) if conclusions else "当前识别数据有限，暂无法形成完整结论。", "conclusions": conclusions, "risks": risks, "suggestions": suggestions}
