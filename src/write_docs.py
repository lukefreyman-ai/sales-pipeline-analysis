"""Render README.md and WALKTHROUGH.md from results/.

    python src/write_docs.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def rows(name):
    with open(RESULTS / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def brl(x):
    return f"R${float(x):,.0f}"


def table(data, cols, headers, n=None, fmt=None):
    fmt = fmt or {}
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in (data[:n] if n else data):
        cells = []
        for c in cols:
            v = r[c]
            if c in fmt:
                cells.append(fmt[c](v))
            else:
                try:
                    f = float(v)
                    cells.append(f"{f:,.0f}" if f == int(f) else f"{f:,.1f}")
                except (TypeError, ValueError):
                    cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main() -> int:
    if not (RESULTS / "metrics.json").exists():
        print("run run.py first", file=sys.stderr)
        return 1
    m = json.loads((RESULTS / "metrics.json").read_text())
    fn = {r["stage"]: r for r in rows("funnel")}
    ch = rows("channel")
    seg = rows("segment")
    cyc = rows("cycle_band")
    coh = rows("cohort_curve")
    conc = {r["bucket"]: r for r in rows("concentration")}
    lead = rows("lead_type")
    rep = rows("rep")
    act = rows("activation_window")
    dec = rows("declared")
    cen = rows("censored_deals")[0]

    fast = cyc[0]
    slow = cyc[-1]
    unknown = [r for r in ch if r["channel"] == "unknown"][0]
    paid = [r for r in ch if r["channel"] == "paid_search"][0]
    email = [r for r in ch if r["channel"] == "email"][0]
    social = [r for r in ch if r["channel"] == "social"][0]
    organic = [r for r in ch if r["channel"] == "organic_search"][0]
    big = [r for r in lead if r["lead_type"] == "online_big"][0]
    offline = [r for r in lead if r["lead_type"] == "offline"][0]
    w60 = [r for r in act if r["window_days"] == "60"][0]
    best_rep, worst_rep = rep[0], rep[-1]
    declared_nonzero = sum(int(r["won"]) for r in dec if r["declared_band"][0] in "234")

    zero_pct = round(100 * m["won_deals_with_zero_gmv"] / m["won"], 1)
    unknown_pct = round(100 * int(unknown["mqls"]) / m["mqls"], 1)

    readme = f"""# sales-pipeline-analysis

A lead-to-revenue analysis of {m['mqls']:,} real sales leads, {m['won']:,} closed
deals and {m['order_lines']:,} order lines, written in SQL and run in DuckDB.
Funnel conversion, win rates, sales cycle, cohort revenue and the question most
pipeline reporting skips: how much of what the team closed ever turned into money.

**Dashboard:** https://lukefreyman-ai.github.io/sales-pipeline-analysis/dashboard/
(one HTML file, no JavaScript, generated from `results/`).

Every number below is written by `run.py` into `results/` and injected into this
file by `src/write_docs.py`.

## Problem

A sales team reports on deals won. Finance reports on revenue booked. The two
numbers rarely meet, so nobody can say what a lead from a given channel is actually
worth. This project joins a real marketing funnel to the real orders the resulting
customers went on to generate, and prices every stage of the pipeline in revenue
rather than in deal counts.

## Data

Two public datasets released by Olist, a Brazilian marketplace, under CC BY-NC-SA
4.0, pulled by `src/download.py` from a plain-CSV mirror
(github.com/mara/mara-olist-ecommerce-data):

- *Marketing Funnel by Olist*: {m['mqls']:,} marketing qualified leads
  ({m['mql_window'][0]} to {m['mql_window'][1]}) and the {m['won']:,} that closed,
  with channel, business segment, lead type, the sales rep who closed, and the
  close date.
- *Brazilian E-Commerce Public Dataset by Olist*: {m['order_lines']:,} order lines
  ({m['order_window'][0][:10]} to {m['order_window'][1][:10]}) with the seller on
  each line, which is the key that links a won deal to the revenue it produced.

Currency is Brazilian reais as published. Revenue is item price, excluding freight
and excluding cancelled and unavailable orders.

## Approach

`sql/` holds ten files that run in order. `01_staging.sql` builds three views and
the two things the rest of the analysis stands on: `pipeline`, one row per lead with
whether and when it closed, and `seller_revenue`, one row per won deal with the
orders and revenue the seller produced. Everything after that is a reporting query
over those two.

The funnel is four stages, not two: lead, deal won, seller activated, seller scaled.
Activation is the stage that normally goes unmeasured, and it is where most of the
pipeline dies.

## Findings

**1. Closing the deal is less than half the job.** {m['won']:,} of {m['mqls']:,}
leads closed, {m['mql_to_won_pct']}%. Of those, only {m['activated']:,}
({m['won_to_activated_pct']}%) ever booked a single order, so
{m['won_deals_with_zero_gmv']:,} won deals, {zero_pct}% of everything the team
closed, produced no revenue at all.

{table(rows('funnel'), ['stage', 'leads', 'pct_of_mqls', 'step_conversion_pct'],
       ['stage', 'count', '% of leads', '% of stage above'])}

That is not a data artifact. The order data stops on
{m['order_window'][1][:10]} while deals were still being won until
{cen['last_won_date'][:10]}, so {m['won_after_order_data_ends']} deals never had a
chance. Restricting to the {w60['won_with_full_window']} deals that had a full 60
days to activate still only gets to
{w60['activation_in_window_pct']}% activating inside the window and
{w60['activation_pct']}% activating ever.

**2. Revenue is concentrated to the point of being a different business.** The top
5% of won sellers produced {conc['top 5%']['pct_of_gmv']}% of all
{brl(m['gmv_from_won_deals_brl'])}. The bottom half produced
{conc['bottom 50%']['gmv_brl']}.

{table(rows('concentration'), ['bucket', 'sellers', 'gmv_brl', 'pct_of_gmv'],
       ['seller group', 'sellers', 'revenue', '% of revenue'],
       fmt={'gmv_brl': brl})}

**3. Speed predicts revenue, and it is not close.** Deals closed within a week
activate {fast['activation_pct']}% of the time; deals that took more than 90 days
activate {slow['activation_pct']}% and bring {brl(slow['gmv_per_won_brl'])} per won
deal against {brl(fast['gmv_per_won_brl'])}. Median cycle is
{int(m['median_cycle_days'])} days, mean is
{float(rows('cycle_overall')[0]['mean_days']):.0f}, which is the signature of a long
tail that should be qualified out earlier.

{table(rows('cycle_band'), ['cycle_band', 'won', 'activation_pct',
                            'gmv_per_won_brl'],
       ['days to close', 'won', 'activated %', 'revenue per won deal'],
       fmt={'gmv_per_won_brl': brl})}

**4. Win rate by channel ranks the channels differently from revenue per lead.**
paid_search wins {paid['win_rate_pct']}% against email at {email['win_rate_pct']}%.
But social, which wins {social['win_rate_pct']}% of
{int(social['mqls']):,} leads, returns {brl(social['gmv_per_mql_brl'])} per lead
against {brl(organic['gmv_per_mql_brl'])} for organic search. Ranking channels on
win rate alone would keep social and starve organic.

{table([r for r in ch if int(r['mqls']) >= 100],
       ['channel', 'mqls', 'won', 'win_rate_pct', 'activated', 'gmv_brl',
        'gmv_per_mql_brl', 'median_cycle_days'],
       ['channel', 'leads', 'won', 'win %', 'activated', 'revenue',
        'revenue per lead', 'median cycle days'],
       fmt={'gmv_brl': brl, 'gmv_per_mql_brl': brl})}

**5. The best-performing channel is a measurement failure.**
{int(unknown['mqls']):,} leads, {unknown_pct}% of the pipeline, have no channel
recorded. They win at {unknown['win_rate_pct']}% and return
{brl(unknown['gmv_per_mql_brl'])} per lead, the highest of any group. Until that is
fixed, every channel number in this analysis is understated by an unknown amount,
and the budget is being set on {100 - unknown_pct:.1f}% of the evidence.

**6. The team's own lead labels are the strongest predictor it already has.**
Leads labelled `online_big` returned {brl(big['gmv_per_won_brl'])} per won deal
against {brl(offline['gmv_per_won_brl'])} for `offline`, a
{float(big['gmv_per_won_brl']) / float(offline['gmv_per_won_brl']):.0f} times gap.

{table(rows('lead_type'), ['lead_type', 'won', 'activated', 'gmv_brl',
                           'gmv_per_won_brl'],
       ['lead type', 'won', 'activated', 'revenue', 'revenue per won deal'],
       fmt={'gmv_brl': brl, 'gmv_per_won_brl': brl})}

**7. What the lead says about itself is worthless.** Only {declared_nonzero} of
{m['won']:,} leads declared any monthly revenue, and not one of them ever booked an
order. Every real Brazilian real of revenue came from a lead that declared zero.
The field should be dropped from the qualification script.

**8. Reps differ more on what they close than on how much.** Across the
{m['reps_compared']} reps with 20 or more won deals, revenue per won deal runs from
{brl(worst_rep['gmv_per_won_brl'])} to {brl(best_rep['gmv_per_won_brl'])}. The top
rep by revenue closed {best_rep['won']} deals; another rep closed
{max(int(r['won']) for r in rep)} and produced less.

**9. Cohorts build slowly and plateau.** Across cohorts observed for three months or
more, {coh[0]['pct_active']}% of a cohort sells in its close month, rising to
{max(float(r['pct_active']) for r in coh):.1f}% by month
{max(coh, key=lambda r: float(r['pct_active']))['months_since_won']}, then flattening.
Cumulative revenue per won deal reaches
{brl(max(float(r['gmv_per_won_deal_brl']) for r in coh))} at the peak month.

{table(coh, ['months_since_won', 'cohort_deals', 'active_sellers', 'pct_active',
             'gmv_per_won_deal_brl'],
       ['months since close', 'deals in cohorts', 'sellers selling', '% of cohort',
        'revenue per won deal'],
       fmt={'gmv_per_won_deal_brl': brl})}

## Recommendation

1. **Report activation, not wins.** A won deal that never ships is not revenue, and
   {zero_pct}% of wins never shipped. Move the commission trigger or at least the
   dashboard headline to first order booked.
2. **Fix channel attribution before touching channel budget.** {unknown_pct}% of
   leads are untagged and they are the best-performing group in the data.
3. **Put a hard qualification gate at 30 days.** Deals past 90 days activate
   {slow['activation_pct']}% of the time. The pipeline past that point is costing
   rep hours, not producing revenue.
4. **Onboard for the first 60 days, not the first week.** Median time from close to
   first order is {int(m['median_days_to_first_order'])} days, and cohort activity
   is still climbing at month 3. Whatever happens in that gap decides whether the
   deal was worth closing.
5. **Drop the declared-revenue question** from qualification and replace it with the
   lead type label, which actually separates outcomes.

## Limitations

- The order data ends {m['order_window'][1][:10]} and deals were won until
  {cen['last_won_date'][:10]}. Late cohorts are right-censored. Finding 1 is restated
  on a fair window for that reason; the cohort curves only use cohort-months the
  order data fully covers.
- Revenue is marketplace GMV for the seller, not Olist's own take. A commission rate
  would change the ranking of segments if it varied by segment, and it is not
  published.
- A lead that did not close has no sales rep recorded, so a true per-rep win rate
  cannot be computed. Rep comparisons here are on won deals only, which flatters
  reps who were handed better leads.
- Two datasets, two keys, one join. A won deal is linked to revenue through
  `seller_id`. Sellers who existed before the funnel data starts are in the order
  data but not attributable to a lead.
- One marketplace, 2017 to 2018, in Brazil. The mechanics transfer; the rates do not.

## Reproduce

```
python -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python src/download.py        # ~70 MB of public CSVs
./.venv/bin/python run.py                 # runs sql/ in order, writes results/
./.venv/bin/python src/build_dashboard.py # rebuilds dashboard/index.html
./.venv/bin/python src/write_docs.py      # rewrites this file and WALKTHROUGH.md
```
"""

    walk = f"""# Walkthrough

Written so the project can be explained out loud. Each step says what was done, why,
and what came out of it.

## The one-paragraph version

Olist, a Brazilian marketplace, published two datasets: its marketing funnel, which
is {m['mqls']:,} sales leads and the {m['won']:,} that closed, and its order data,
which is {m['order_lines']:,} order lines. They share a key, the seller ID. Joining
them turns a sales funnel into a revenue funnel, and the headline is that
{m['won_to_activated_pct']}% of won deals ever booked a single order. The team was
reporting {m['won']:,} wins; finance saw {m['activated']:,} customers.

## Step 1: why DuckDB

The data is about 70 MB of CSV. That is too big to be comfortable in a spreadsheet
and far too small to need a database server. DuckDB reads CSV files directly with
`read_csv_auto`, runs standard SQL over them in-process, and needs no setup, so the
whole project is `pip install duckdb` and a folder of `.sql` files.

Running it is one command. `run.py` executes every file in `sql/` in order, exports
every table whose name starts with `rpt_` to `results/`, and writes
`results/metrics.json`. Adding an analysis means adding a SQL file, nothing else.

## Step 2: build two things, then query only those

`01_staging.sql` creates three typed views over the raw CSVs, and then the two
objects everything else uses:

- `pipeline`: one row per lead, with the channel it came from and, if it closed, the
  rep, the segment, the close date and the cycle length. Leads that never closed are
  still here, which is what makes a win rate possible.
- `seller_revenue`: one row per won deal, with the orders, items and revenue the
  resulting seller produced, and how many days passed before the first order.

Everything after that is a reporting query. This matters in an interview: the
analysis is not nine clever queries, it is two careful ones and seven simple ones.

## Step 3: define the funnel honestly

The obvious funnel is lead, then won. That funnel says the business converts
{m['mql_to_won_pct']}% and stops there.

The funnel I built has four stages, because the two extra ones are where the money
is: lead, won, activated (the seller booked at least one order), scaled (ten or
more orders). Of {m['won']:,} wins, {m['activated']:,} activated and
{fn['Seller scaled (10+ orders)']['leads']} scaled.

## Step 4: the censoring problem, and how I handled it

First time through, activation looked like {m['won_to_activated_pct']}% and I nearly
wrote that down as the finding.

Then I checked the dates. The order data ends {m['order_window'][1][:10]}. Deals were
won until {cen['last_won_date'][:10]}. So {m['won_after_order_data_ends']} deals are
counted as failures when the data simply stops before they could succeed, and
{cen['won_with_under_60_days']} had less than 60 days of observation.

`sql/10_censoring.sql` restates it: of the {w60['won_with_full_window']} deals that
had a full 60 days, {w60['activation_in_window_pct']}% activated inside that window
and {w60['activation_pct']}% activated eventually. The headline barely moves, which
is the point. Checking it was still necessary, and in an interview the right answer
to "how do you know?" is "I restricted to the deals that had a fair window".

The same correction is in the cohort query: a cohort-month only counts if the order
data covers it, so the curves are not dragged down by months that were never
observed.

## Step 5: price every stage in money, not counts

Counting deals makes every deal look the same. Three cuts fixed that.

Revenue per lead, not win rate, for channels. Social wins
{social['win_rate_pct']}% of its leads and returns
{brl(social['gmv_per_mql_brl'])} per lead; organic search wins
{organic['win_rate_pct']}% and returns {brl(organic['gmv_per_mql_brl'])}. Ranking on
win rate puts them in the wrong order.

Revenue per won deal for lead types and reps. `online_big` returns
{brl(big['gmv_per_won_brl'])} per won deal, `offline` returns
{brl(offline['gmv_per_won_brl'])}.

Concentration, because averages lie when a distribution is this skewed. The top 5% of
sellers are {conc['top 5%']['pct_of_gmv']}% of revenue and the bottom half are zero.
Quoting a mean revenue per won deal would describe no actual deal.

## Step 6: the finding I did not expect

{int(unknown['mqls']):,} leads, {unknown_pct}% of the pipeline, have a blank channel.
They have the highest win rate in the data, {unknown['win_rate_pct']}%, and the
highest revenue per lead, {brl(unknown['gmv_per_mql_brl'])}.

I excluded them from the best and worst channel comparison, because "unknown" is not
a channel. But it is the most actionable thing in the project: a fifth of the
pipeline is unattributed, and it is the best fifth, so every channel number is
understated and nobody knows by how much.

## Step 7: the dashboard

`src/build_dashboard.py` reads the same `results/` files and writes one HTML file
with inline SVG. No JavaScript, no CDN, no build step. It is generated from the
results, so it cannot disagree with the SQL, and it opens from a double click.

## Common questions

**Why is activation so low? Is the data broken?**
Partly observation window, mostly real. Correcting for censoring moves ever-activated
from {m['won_to_activated_pct']}% to {w60['activation_pct']}%, so about
{100 - float(w60['activation_pct']):.0f}% of won deals genuinely never sold anything.

**What would you change about the sales process tomorrow?**
Move the headline metric from deals won to first order booked, and put a
qualification gate at 30 days. Deals that take more than 90 days activate
{slow['activation_pct']}% of the time.

**Why not model it or score the leads?**
There is nothing here a model answers that a cut does not. The lead type label
already separates revenue per won deal by a factor of
{float(big['gmv_per_won_brl']) / float(offline['gmv_per_won_brl']):.0f}. Fix the
attribution gap first; a model trained on {unknown_pct}% unlabelled channel data
would learn the gap.

**What is the weakest part?**
The rep comparison. A lead that did not close has no rep attached, so I cannot
compute a real win rate per rep, only outcomes on deals they already won. That
flatters whoever was handed the best leads.
"""

    (ROOT / "README.md").write_text(readme)
    (ROOT / "WALKTHROUGH.md").write_text(walk)
    print(f"wrote README.md ({len(readme):,} chars) and WALKTHROUGH.md ({len(walk):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
