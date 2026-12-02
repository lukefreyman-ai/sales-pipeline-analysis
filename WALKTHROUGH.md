# Walkthrough

Written so the project can be explained out loud. Each step says what was done, why,
and what came out of it.

## The one-paragraph version

Olist, a Brazilian marketplace, published two datasets: its marketing funnel, which
is 8,000 sales leads and the 842 that closed, and its order data,
which is 112,101 order lines. They share a key, the seller ID. Joining
them turns a sales funnel into a revenue funnel, and the headline is that
45.0% of won deals ever booked a single order. The team was
reporting 842 wins; finance saw 379 customers.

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
10.5% and stops there.

The funnel I built has four stages, because the two extra ones are where the money
is: lead, won, activated (the seller booked at least one order), scaled (ten or
more orders). Of 842 wins, 379 activated and
111 scaled.

## Step 4: the censoring problem, and how I handled it

First time through, activation looked like 45.0% and I nearly
wrote that down as the finding.

Then I checked the dates. The order data ends 2018-09-03. Deals were
won until 2018-11-14. So 48 deals are
counted as failures when the data simply stops before they could succeed, and
115 had less than 60 days of observation.

`sql/10_censoring.sql` restates it: of the 727 deals that
had a full 60 days, 32.6% activated inside that window
and 50.6% activated eventually. The headline barely moves, which
is the point. Checking it was still necessary, and in an interview the right answer
to "how do you know?" is "I restricted to the deals that had a fair window".

The same correction is in the cohort query: a cohort-month only counts if the order
data covers it, so the curves are not dragged down by months that were never
observed.

## Step 5: price every stage in money, not counts

Counting deals makes every deal look the same. Three cuts fixed that.

Revenue per lead, not win rate, for channels. Social wins
5.6% of its leads and returns
R$32 per lead; organic search wins
11.8% and returns R$90. Ranking on
win rate puts them in the wrong order.

Revenue per won deal for lead types and reps. `online_big` returns
R$2,308 per won deal, `offline` returns
R$187.

Concentration, because averages lie when a distribution is this skewed. The top 5% of
sellers are 67.3% of revenue and the bottom half are zero.
Quoting a mean revenue per won deal would describe no actual deal.

## Step 6: the finding I did not expect

1,159 leads, 14.5% of the pipeline, have a blank channel.
They have the highest win rate in the data, 16.7%, and the
highest revenue per lead, R$185.

I excluded them from the best and worst channel comparison, because "unknown" is not
a channel. But it is the most actionable thing in the project: a fifth of the
pipeline is unattributed, and it is the best fifth, so every channel number is
understated and nobody knows by how much.

## Step 7: the dashboard

`src/build_dashboard.py` reads the same `results/` files and writes one HTML file
with inline SVG. No JavaScript, no CDN, no build step. It is generated from the
results, so it cannot disagree with the SQL, and it opens from a double click.

## Questions to expect

**Why is activation so low? Is the data broken?**
Partly observation window, mostly real. Correcting for censoring moves ever-activated
from 45.0% to 50.6%, so about
49% of won deals genuinely never sold anything.

**What would you change about the sales process tomorrow?**
Move the headline metric from deals won to first order booked, and put a
qualification gate at 30 days. Deals that take more than 90 days activate
20.7% of the time.

**Why not model it or score the leads?**
There is nothing here a model answers that a cut does not. The lead type label
already separates revenue per won deal by a factor of
12. Fix the
attribution gap first; a model trained on 14.5% unlabelled channel data
would learn the gap.

**What is the weakest part?**
The rep comparison. A lead that did not close has no rep attached, so I cannot
compute a real win rate per rep, only outcomes on deals they already won. That
flatters whoever was handed the best leads.
