"""Render dashboard/index.html from results/. Every number and bar length on the
page comes from the CSV files run.py wrote, so the dashboard cannot drift from
the SQL. Single file, no JavaScript, no external requests.

    python src/build_dashboard.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT = ROOT / "dashboard" / "index.html"

INK = "#17181a"
MUTED = "#6b6f76"
BAR = "#2f6fdb"
BAR2 = "#b9c6dd"
NEG = "#b4453c"
GRID = "#e6e7ea"


def rows(name):
    with open(RESULTS / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def fnum(x, nd=0):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "-"
    return f"{v:,.{nd}f}"


def brl(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "-"
    return f"R${v:,.0f}"


def hbars(data, value_fmt, width=560, row_h=26, pad_left=170, color=BAR):
    """data: list of (label, value, note). Horizontal bars, longest on top."""
    if not data:
        return ""
    vmax = max(abs(v) for _, v, _ in data) or 1
    h = row_h * len(data) + 8
    inner = width - pad_left - 120
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" height="{h}" '
           f'role="img" aria-label="bar chart">']
    for i, (label, v, note) in enumerate(data):
        y = i * row_h + 4
        bw = max(1, abs(v) / vmax * inner)
        out.append(f'<text x="{pad_left - 8}" y="{y + 13}" text-anchor="end" '
                   f'font-size="11" fill="{INK}">{label}</text>')
        out.append(f'<rect x="{pad_left}" y="{y + 3}" width="{bw:.1f}" height="14" '
                   f'rx="2" fill="{color if v >= 0 else NEG}"/>')
        out.append(f'<text x="{pad_left + bw + 6:.1f}" y="{y + 14}" font-size="11" '
                   f'fill="{MUTED}">{value_fmt(v)}{"  " + note if note else ""}</text>')
    out.append("</svg>")
    return "".join(out)


def funnel_svg(data, width=560):
    """data: list of (stage, count, step_pct)."""
    row_h, pad_left, h = 44, 190, 44 * len(data) + 10
    vmax = max(v for _, v, _ in data)
    inner = width - pad_left - 130
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" height="{h}" role="img" '
           f'aria-label="funnel">']
    for i, (stage, v, step) in enumerate(data):
        y = i * row_h + 6
        bw = max(2, v / vmax * inner)
        out.append(f'<text x="{pad_left - 8}" y="{y + 16}" text-anchor="end" '
                   f'font-size="11" fill="{INK}">{stage}</text>')
        out.append(f'<rect x="{pad_left}" y="{y}" width="{bw:.1f}" height="24" rx="2" '
                   f'fill="{BAR if i == 0 else BAR}" opacity="{1 - i * 0.18:.2f}"/>')
        out.append(f'<text x="{pad_left + bw + 8:.1f}" y="{y + 17}" font-size="12" '
                   f'fill="{INK}" font-weight="600">{v:,}</text>')
        if step:
            out.append(f'<text x="{pad_left + 4}" y="{y + 38}" font-size="10" '
                       f'fill="{MUTED}">{step}% of the stage above</text>')
    out.append("</svg>")
    return "".join(out)


def line_svg(xs, series, width=560, height=210, pad=46):
    """series: list of (name, values, color, fmt). Each series is scaled to its own
    maximum, so the shapes are comparable; the legend carries the peak value."""
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
           f'role="img" aria-label="line chart">']
    x0, x1 = pad + 18, width - 12
    y0, y1 = height - pad, 34
    for name, vals, color, fmt in series:
        vmax = max(vals) or 1
        pts = []
        for i, v in enumerate(vals):
            x = x0 + (x1 - x0) * (i / max(1, len(vals) - 1))
            y = y0 - (y0 - y1) * (v / vmax)
            pts.append(f"{x:.1f},{y:.1f}")
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" '
                   f'points="{" ".join(pts)}"/>')
        for i, v in enumerate(vals):
            x = x0 + (x1 - x0) * (i / max(1, len(vals) - 1))
            y = y0 - (y0 - y1) * (v / vmax)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{color}"/>')
    for i, (name, vals, color, fmt) in enumerate(series):
        ly = 12 + i * 13
        out.append(f'<rect x="{x0}" y="{ly - 7}" width="9" height="3" fill="{color}"/>')
        out.append(f'<text x="{x0 + 14}" y="{ly}" font-size="10" fill="{MUTED}">'
                   f'{name}, peak {fmt(max(vals))}</text>')
    out.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{GRID}"/>')
    for i, x in enumerate(xs):
        px = x0 + (x1 - x0) * (i / max(1, len(xs) - 1))
        out.append(f'<text x="{px:.1f}" y="{y0 + 14}" text-anchor="middle" '
                   f'font-size="10" fill="{MUTED}">{x}</text>')
    out.append("</svg>")
    return "".join(out)


def card(title, note, body):
    return (f'<section class="card"><h2>{title}</h2>'
            f'<p class="note">{note}</p>{body}</section>')


def table(headers, body_rows):
    th = "".join(f"<th>{h}</th>" for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
                 for r in body_rows)
    return (f'<div class="scroll"><table><thead><tr>{th}</tr></thead>'
            f'<tbody>{tr}</tbody></table></div>')


def main() -> int:
    if not (RESULTS / "metrics.json").exists():
        print("run run.py first", file=sys.stderr)
        return 1
    m = json.loads((RESULTS / "metrics.json").read_text())
    funnel = rows("funnel")
    channel = rows("channel")
    segment = rows("segment")
    cycle = rows("cycle_band")
    cohort = rows("cohort_curve")
    conc = rows("concentration")
    lead = rows("lead_type")
    act = rows("activation_window")

    kpis = [
        ("Leads worked", f"{m['mqls']:,}", f"{m['mql_window'][0]} to {m['mql_window'][1]}"),
        ("Deals won", f"{m['won']:,}", f"{m['mql_to_won_pct']}% of leads"),
        ("Won deals that ever sold", f"{m['activated']:,}",
         f"{m['won_to_activated_pct']}% of wins"),
        ("Revenue from won deals", brl(m['gmv_from_won_deals_brl']),
         f"top 5% of sellers are {m['top5pct_share_of_gmv']}%"),
        ("Median sales cycle", f"{int(m['median_cycle_days'])} days",
         f"median {int(m['median_days_to_first_order'])} days to first order"),
        ("Won deals with no revenue", f"{m['won_deals_with_zero_gmv']:,}",
         f"{round(100 * m['won_deals_with_zero_gmv'] / m['won'], 1)}% of wins"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><div class="kpi-l">{a}</div>'
        f'<div class="kpi-v">{b}</div><div class="kpi-n">{c}</div></div>'
        for a, b, c in kpis)

    cards = [
        card("Lead to revenue funnel",
             "Each bar is the count reaching that stage. Activation means the seller "
             "the deal created booked at least one order.",
             funnel_svg([(r["stage"], int(r["leads"]),
                          r["step_conversion_pct"] or "") for r in funnel])),
        card("Win rate by channel",
             "Channels with at least 100 leads. The untagged group is a measurement "
             "gap, not a channel.",
             hbars([(r["channel"], float(r["win_rate_pct"]),
                     f'{int(r["mqls"]):,} leads')
                    for r in channel if int(r["mqls"]) >= 100],
                   lambda v: f"{v:.1f}%")),
        card("Revenue per lead by channel",
             "Won-deal revenue divided by every lead the channel delivered, which is "
             "what the channel actually returns.",
             hbars([(r["channel"], float(r["gmv_per_mql_brl"]), "")
                    for r in channel if int(r["mqls"]) >= 100],
                   brl, color=BAR)),
        card("Speed and what follows it",
             "Won deals grouped by how long they took to close, then the share that "
             "went on to sell and the revenue each produced.",
             table(["Cycle band", "Won", "Activated %", "Revenue per won deal"],
                   [(r["cycle_band"], fnum(r["won"]), r["activation_pct"] + "%",
                     brl(r["gmv_per_won_brl"])) for r in cycle])),
        card("Cohort revenue after the close",
             "Cohorts are grouped by the month the deal closed; only cohort-months "
             "fully covered by the order data are counted.",
             line_svg([f"m{r['months_since_won']}" for r in cohort],
                      [("share of cohort selling",
                        [float(r["pct_active"]) for r in cohort], BAR,
                        lambda v: f"{v:.0f}%"),
                       ("revenue per won deal",
                        [float(r["gmv_per_won_deal_brl"]) for r in cohort], NEG,
                        brl)])),
        card("Revenue concentration",
             "Won sellers ranked by revenue, grouped into quantiles.",
             hbars([(r["bucket"], float(r["pct_of_gmv"]),
                     f'{int(r["sellers"]):,} sellers') for r in conc],
                   lambda v: f"{v:.1f}%")),
        card("Lead type",
             "The label the sales team put on the lead before it closed.",
             table(["Lead type", "Won", "Activated", "Revenue per won deal"],
                   [(r["lead_type"].replace("_", " "), fnum(r["won"]),
                     fnum(r["activated"]), brl(r["gmv_per_won_brl"]))
                    for r in lead])),
        card("Top segments by revenue",
             "Business segments with at least 10 won deals.",
             table(["Segment", "Won", "Activation %", "Revenue per won deal"],
                   [(r["segment"].replace("_", " "), fnum(r["won"]),
                     r["activation_pct"] + "%", brl(r["gmv_per_won_brl"]))
                    for r in segment[:10]])),
        card("Activation measured on a fair window",
             "The order data stops before the last deal was won, so late deals cannot "
             "show revenue. These rows only count deals that had the full window.",
             table(["Window", "Deals with full window", "Activated ever",
                    "Activated inside window"],
                   [(f'{r["window_days"]} days', fnum(r["won_with_full_window"]),
                     f'{fnum(r["activated_ever"])} ({r["activation_pct"]}%)',
                     f'{fnum(r["activated_in_window"])} '
                     f'({r["activation_in_window_pct"]}%)') for r in act])),
    ]

    html = f"""<title>Olist pipeline dashboard</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #fbfbfc; color: {INK};
         font: 14px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; padding-block: 32px; padding-left: 20px;
           padding-right: 20px; }}
  h1 {{ font-size: 22px; margin: 0 0 4px; letter-spacing: -0.01em; }}
  .sub {{ color: {MUTED}; font-size: 12px; margin: 0 0 24px; }}
  .kpis {{ display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
           margin-bottom: 24px; }}
  .kpi {{ background: #fff; border: 1px solid {GRID}; border-radius: 6px; padding: 14px 16px; }}
  .kpi-l {{ font-size: 11px; color: {MUTED}; text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-v {{ font-size: 24px; font-weight: 600; margin-top: 4px; letter-spacing: -0.02em; }}
  .kpi-n {{ font-size: 11px; color: {MUTED}; margin-top: 2px; }}
  .grid {{ display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); }}
  .card {{ background: #fff; border: 1px solid {GRID}; border-radius: 6px; padding: 16px 18px; }}
  .card h2 {{ font-size: 14px; margin: 0 0 2px; }}
  .note {{ font-size: 11px; color: {MUTED}; margin: 0 0 12px; }}
  .scroll {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; min-width: 300px; }}
  th {{ text-align: left; font-weight: 600; color: {MUTED}; font-size: 10px;
        text-transform: uppercase; letter-spacing: 0.04em; padding: 4px 6px;
        border-bottom: 1px solid {GRID}; }}
  td {{ padding: 5px 6px; border-bottom: 1px solid #f2f3f5; }}
  td:not(:first-child) {{ text-align: right; font-variant-numeric: tabular-nums; }}
  footer {{ color: {MUTED}; font-size: 11px; margin-top: 24px; }}
  @media (max-width: 480px) {{ .grid {{ grid-template-columns: 1fr; }} }}
</style>
<div class="wrap">
  <h1>Olist sales pipeline and revenue</h1>
  <p class="sub">{m['mqls']:,} marketing qualified leads, {m['won']:,} closed deals and
  {m['order_lines']:,} order lines. Leads {m['mql_window'][0]} to {m['mql_window'][1]};
  orders {m['order_window'][0][:10]} to {m['order_window'][1][:10]}.
  Source: Olist public marketing funnel and e-commerce datasets. Built by
  <code>run.py</code> and <code>src/build_dashboard.py</code>.</p>
  <div class="kpis">{kpi_html}</div>
  <div class="grid">{''.join(cards)}</div>
  <footer>Currency is Brazilian reais, as published. Revenue is item price and
  excludes freight and cancelled or unavailable orders.</footer>
</div>
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html)
    print(f"wrote {OUT.relative_to(ROOT)}  {len(html):,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
