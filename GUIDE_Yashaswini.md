# Your guide: what to do now, step by step

The analysis, SQL, dashboard app and report are done. What is left needs YOUR accounts (GitHub, Streamlit, the submit form). It takes about 45 minutes.

## Step 1. Put the code on GitHub (10 min)
1. Go to github.com, sign in, click **New repository**. Name: `zippto-night-owl`. Choose **Public**. Click Create.
2. Click **uploading an existing file**. Unzip `zippto-night-owl.zip` on your computer and drag in everything from inside the folder (src, sql, data, outputs, report, app.py, README.md, run_all.sh, requirements.txt, requirements-pipeline.txt, .gitignore).
3. Commit message: "Add cleaning, SQL and analysis code". Click **Commit changes**.
4. The checklist says "commits across the 5 days". So do not upload everything at once if you can help it: upload `src/` and `sql/` today, `app.py` + `data/` tomorrow, the report on a later day. Each upload is one commit.
5. Your repo must be created after 21 Dec 12 AM. Today is 21 Dec, so this is fine.

## Step 2. Put the dashboard online (15 min)
1. Go to share.streamlit.io and sign in with GitHub.
2. Click **Create app**, choose your repo `zippto-night-owl`, branch `main`, main file `app.py`. Click **Deploy**.
3. Wait 2-5 minutes. You get a link like `https://yourname-zippto-night-owl.streamlit.app`.
4. Open that link in an **incognito window**. It must open without login. Click the filters (city, hour band, week, experiment group) to check they work.

## Step 3. Finish the report (10 min)
1. Open `report/Zippto_Night_Owl_Report.docx`. Replace the two lines `[PASTE LIVE DASHBOARD LINK HERE]` and `[PASTE GITHUB REPO LINK HERE]` (page 2 and section 5) with your real links.
2. Save as PDF. Upload this PDF to your repo (`report/Zippto_Night_Owl_Report.pdf`, replacing the old one). The GitHub link to this PDF is your public report link.
   (Or upload the .docx to Google Drive, open it as a Google Doc, Share -> Anyone with the link -> Viewer.)
3. The CFO memo is page 1 of the report, as the rules ask.

## Step 4. Submit (5 min). Links lock after you submit, so test each link first.
- Repository: your GitHub repo link
- Live dashboard link: your Streamlit link
- Report link: your PDF/Google Doc link
- "What you built, in 3 lines" (this is about 530 characters, limit is 600):

> I cleaned 340k raw Zippto orders (UTC to IST, 13 city spellings, 3,702 duplicates, test and refund rows) and found night orders lose Rs 21.5 each while day orders earn Rs 97.2, driven by the fixed Rs 2,300 store-night cost; Bengaluru and Mumbai are near break-even, Gurugram and Hyderabad far below. The free-delivery test lifts night orders 14.9% but the lift fades to about 0% by week 8 and margin falls. Built in Python and DuckDB SQL with a Streamlit dashboard and CFO memo; next I would run a 4-week pilot on 10 night stores.

## Before you tick "I did this analysis myself"
The rules allow AI tools, but they also say you must understand every line, and half your score is the 20-minute walkthrough. So before you submit:
- On your laptop, run `bash run_all.sh raw` once yourself (dataset unzipped into a `raw` folder) so you have seen it work. Or at least run `python src/clean.py raw outputs` and read the output.
- Read this guide's last section and the report once. If something is unclear, ask me and I will explain it in simple words.

---

## Walkthrough prep: the three things they will ask

**1. "Tell me about a cleaning decision."**
Best one: the timezone. `legacy_pos` rows are stamped in UTC (they end with Z), `app` rows in IST. India is UTC+5:30, so I add 5 hours 30 minutes to the 102,224 UTC rows. It matters because night means 00:00-04:00 IST: a legacy order stamped 20:00 UTC is really 01:30 IST, a night order. Without the fix 17,710 orders land in the wrong night/day bucket. How I knew it was right: the same order appears in both systems 1,547 times, and after +5:30 the two timestamps match every time.
Other good ones: duplicates (same order_id twice, keep one, 3,702), refunds (separate negative -R rows, attached back to the original order so a night order's refund stays a night refund).

**2. "How did you compute margin?"**
Per delivered order: net revenue = 22% x (GMV - discount) + delivery fee. Subtract rider cost for that hour (Rs 58 at night, about Rs 34 by day), subtract Rs 7 packaging. For night orders also subtract the night store cost: Rs 2,300 per night-enabled store per night, for all 16 stores and all 56 nights since launch, divided over that store-night's orders (about Rs 70 per order). Result: night -Rs 21.5, day +Rs 97.2. Before the store cost night is +Rs 48.7, so the problem is volume per store, not the customers.

**3. "Could your experiment result be wrong?"**
Yes, say it honestly: only 8 weeks; the festive season overlaps; the lift fades each week so the 14.9% average is an early number; I checked randomisation (group sizes, city mix, pre-launch orders balanced; account age differs by about 3 days out of 255 and the result is the same after adjusting); conversion did not change significantly (p=0.38), so free delivery only made existing night users order more; and I cannot rule out spillovers between groups.

Also know these numbers cold: 340,249 raw rows -> 316,981 delivered clean orders; 3,702 duplicates; 102,224 UTC rows; night share 16.89%; night margin -21.52 vs day 97.17; Hyderabad worst city (-52.14); night repeat rate 85.72%; experiment lift 14.85%.
