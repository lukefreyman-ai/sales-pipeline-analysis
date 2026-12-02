# sales-pipeline-analysis

A lead-to-revenue analysis of 8,000 real sales leads, 842 closed
deals and 112,101 order lines, written in SQL and run in DuckDB.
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

- *Marketing Funnel by Olist*: 8,000 marketing qualified leads
  (2017-06-14 to 2018-05-31) and the 842 that closed,
  with channel, business segment, lead type, the sales rep who closed, and the
  close date.
- *Brazilian E-Commerce Public Dataset by Olist*: 112,101 order lines
  (2016-09-04 to 2018-09-03) with the seller on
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

**1. Closing the deal is less than half the job.** 842 of 8,000
leads closed, 10.5%. Of those, only 379
(45.0%) ever booked a single order, so
463 won deals, 55.0% of everything the team
closed, produced no revenue at all.

| stage | count | % of leads | % of stage above |
|---|---|---|---|
| Marketing qualified lead | 8,000 | 100 |  |
| Deal won | 842 | 10.5 | 10.5 |
| Seller activated (1+ order) | 379 | 4.7 | 45 |
| Seller scaled (10+ orders) | 111 | 1.4 | 29.3 |

That is not a data artifact. The order data stops on
2018-09-03 while deals were still being won until
2018-11-14, so 48 deals never had a
chance. Restricting to the 727 deals that had a full 60
days to activate still only gets to
32.6% activating inside the window and
50.6% activating ever.

**2. Revenue is concentrated to the point of being a different business.** The top
5% of won sellers produced 67.3% of all
R$674,005. The bottom half produced
0.0.

| seller group | sellers | revenue | % of revenue |
|---|---|---|---|
| top 5% | 43 | R$453,642 | 67.3 |
| next 15% | 126 | R$168,053 | 24.9 |
| next 30% | 252 | R$52,310 | 7.8 |
| bottom 50% | 421 | R$0 | 0 |

**3. Speed predicts revenue, and it is not close.** Deals closed within a week
activate 56.3% of the time; deals that took more than 90 days
activate 20.7% and bring R$134 per won
deal against R$871. Median cycle is
14 days, mean is
48, which is the signature of a long
tail that should be qualified out earlier.

| days to close | won | activated % | revenue per won deal |
|---|---|---|---|
| 1. 0-7 days | 284 | 56.3 | R$871 |
| 2. 8-30 days | 271 | 50.2 | R$1,222 |
| 3. 31-90 days | 137 | 38 | R$549 |
| 4. 91+ days | 150 | 20.7 | R$134 |

**4. Win rate by channel ranks the channels differently from revenue per lead.**
paid_search wins 12.3% against email at 3.0%.
But social, which wins 5.6% of
1,350 leads, returns R$32 per lead
against R$90 for organic search. Ranking channels on
win rate alone would keep social and starve organic.

| channel | leads | won | win % | activated | revenue | revenue per lead | median cycle days |
|---|---|---|---|---|---|---|---|
| organic_search | 2,296 | 271 | 11.8 | 112 | R$206,996 | R$90 | 14 |
| paid_search | 1,586 | 195 | 12.3 | 101 | R$152,797 | R$96 | 15 |
| social | 1,350 | 75 | 5.6 | 31 | R$43,418 | R$32 | 30 |
| unknown | 1,159 | 193 | 16.7 | 85 | R$214,726 | R$185 | 11 |
| direct_traffic | 499 | 56 | 11.2 | 31 | R$21,885 | R$44 | 10 |
| email | 493 | 15 | 3 | 6 | R$8,485 | R$17 | 21 |
| referral | 284 | 24 | 8.5 | 9 | R$17,887 | R$63 | 19 |
| other | 150 | 4 | 2.7 | 2 | R$6,889 | R$46 | 9 |
| display | 118 | 6 | 5.1 | 2 | R$923 | R$8 | 9 |

**5. The best-performing channel is a measurement failure.**
1,159 leads, 14.5% of the pipeline, have no channel
recorded. They win at 16.7% and return
R$185 per lead, the highest of any group. Until that is
fixed, every channel number in this analysis is understated by an unknown amount,
and the budget is being set on 85.5% of the evidence.

**6. The team's own lead labels are the strongest predictor it already has.**
Leads labelled `online_big` returned R$2,308 per won deal
against R$187 for `offline`, a
12 times gap.

| lead type | won | activated | revenue | revenue per won deal |
|---|---|---|---|---|
| online_big | 126 | 79 | R$290,871 | R$2,308 |
| online_medium | 332 | 171 | R$206,502 | R$622 |
| online_small | 77 | 28 | R$52,475 | R$681 |
| industry | 123 | 41 | R$29,178 | R$237 |
| online_beginner | 57 | 21 | R$22,303 | R$391 |
| offline | 104 | 30 | R$19,404 | R$187 |
| online_top | 14 | 6 | R$8,194 | R$585 |

**7. What the lead says about itself is worthless.** Only 45 of
842 leads declared any monthly revenue, and not one of them ever booked an
order. Every real Brazilian real of revenue came from a lead that declared zero.
The field should be dropped from the qualification script.

**8. Reps differ more on what they close than on how much.** Across the
15 reps with 20 or more won deals, revenue per won deal runs from
R$232 to R$2,676. The top
rep by revenue closed 51 deals; another rep closed
133 and produced less.

**9. Cohorts build slowly and plateau.** Across cohorts observed for three months or
more, 6.8% of a cohort sells in its close month, rising to
34.4% by month
3, then flattening.
Cumulative revenue per won deal reaches
R$235 at the peak month.

| months since close | deals in cohorts | sellers selling | % of cohort | revenue per won deal |
|---|---|---|---|---|
| 0 | 662 | 45 | 6.8 | R$39 |
| 1 | 665 | 143 | 21.5 | R$142 |
| 2 | 665 | 196 | 29.5 | R$208 |
| 3 | 665 | 229 | 34.4 | R$235 |
| 4 | 543 | 179 | 33 | R$206 |
| 5 | 336 | 103 | 30.7 | R$184 |
| 6 | 189 | 56 | 29.6 | R$159 |
| 7 | 73 | 23 | 31.5 | R$116 |

## Recommendation

1. **Report activation, not wins.** A won deal that never ships is not revenue, and
   55.0% of wins never shipped. Move the commission trigger or at least the
   dashboard headline to first order booked.
2. **Fix channel attribution before touching channel budget.** 14.5% of
   leads are untagged and they are the best-performing group in the data.
3. **Put a hard qualification gate at 30 days.** Deals past 90 days activate
   20.7% of the time. The pipeline past that point is costing
   rep hours, not producing revenue.
4. **Onboard for the first 60 days, not the first week.** Median time from close to
   first order is 44 days, and cohort activity
   is still climbing at month 3. Whatever happens in that gap decides whether the
   deal was worth closing.
5. **Drop the declared-revenue question** from qualification and replace it with the
   lead type label, which actually separates outcomes.

## Limitations

- The order data ends 2018-09-03 and deals were won until
  2018-11-14. Late cohorts are right-censored. Finding 1 is restated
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
