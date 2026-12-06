# data-exposure-auditor

A research tool that checks how much old personal data is still sitting
in public view on institutional websites, and flags how sensitive it is,
without ever collecting the data itself.

## What it does

Plenty of personal data that was put online years ago is still a quick
search away: name lists, old result sheets, scanned documents. A lot of
it predates GDPR and was never cleaned up. This tool audits a set of
institutional websites, finds publicly reachable documents, and records
only *what kind* of data is exposed (names, ID numbers, and so on) and
whether it counts as sensitive, never the actual values.

The point isn't to collect anyone's data. It's to measure the scale of
the problem: how much is out there, and how much of it is the kind that
really shouldn't be.

## Tech

Python (details to be firmed up as the project takes shape).

## How to run

The synthetic part uses only the Python standard library (3.12). The real-data
part also needs `pypdf` (`pip install -r requirements.txt`).
Run these from the repo root.

1. Generate the fake dataset (200 made-up documents, seed 42):

   ```
   python generate.py
   ```

   This writes `data/synthetic/documents.csv` and `data/synthetic/truth.csv`.
   All values in it are invented.

2. Run the audit:

   ```
   python run.py
   ```

   This writes `results/results.csv`: one row per document with a 0/1 flag
   per category and a label (`sensitive`, `ordinary` or `none`). The text
   itself is never written to the results.

3. Work out the results:

   ```
   python analyze.py
   ```

   This compares `results/results.csv` with `data/synthetic/truth.csv` and
   writes `results/summary.md`: precision, recall and F1 for each detector,
   the share of pre-GDPR documents with personal data that are sensitive
   (with a 95% Wilson interval), and the same share split by institution
   type and by city size.

4. Run the tests:

   ```
   python -m unittest discover -s tests -t . -v
   ```

## Real data

Everything under `data/real/` stays on your machine and is never committed,
because it points to real documents.

1. Make `data/real/sites.csv` in the same format as
   `data/real/sites.example.csv` (site id, domain, institution type, city size).

2. Find PDFs on those sites through the Internet Archive:

   ```
   python discover.py
   ```

   This writes `data/real/candidates.csv` with the link, the date the archive
   first saw it, and whether that is before GDPR (25 May 2018).

3. Check the pre-GDPR ones that are still online:

   ```
   python collect.py
   ```

   This takes up to 50 pre-GDPR PDFs per site, downloads each one once (with a
   pause between requests), reads the text in memory and runs the detectors.
   Only the 0/1 flags and the label go to `data/real/results.csv`; the files
   and the text are never saved.

   To check more documents later without redoing the ones already checked:

   ```
   python collect.py more
   ```

   This adds up to 200 more pre-GDPR PDFs per site to the same results file and
   saves every 100 documents.

4. Make the sheet for manual checking:

   ```
   python label_sheet.py
   ```

   This picks 50 random readable documents and writes `data/real/labels.csv`
   with their links and an empty 0/1 column per category. The detector's
   answers are not in the sheet, so they cannot influence the labelling. Open
   each document yourself and fill in the columns. Running it again never
   overwrites the sheet.

   Two extra sheets help where the random one has too few hits:

   ```
   python label_sheet.py targeted
   python label_sheet.py cnp
   ```

   `targeted` writes `data/real/labels_targeted.csv` with up to 15 documents the
   auditor marked sensitive and up to 15 whose link looks like a list of people
   (results, admissions, olympiads), skipping the ones already in `labels.csv`.
   Only precision is meaningful on this sheet. `cnp` writes
   `data/real/labels_cnp.csv` with every document flagged with a CNP, so each one
   can be confirmed by hand.

5. Work out the real results:

   ```
   python real_summary.py
   ```

   This writes `results/real_summary.md`: how many pre-GDPR PDFs are still
   online and readable, the share labelled sensitive (overall, per institution
   type and per city size, with 95% Wilson intervals), how often each category
   appears, and, once labels are filled in, precision, recall and F1 against
   your labels, the same check on the targeted sheet, and how many flagged CNPs
   were confirmed. It holds only aggregate numbers, so it is safe to commit.
