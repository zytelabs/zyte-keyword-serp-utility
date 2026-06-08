---
name: zyte-serp
description: >
  Run the Zyte keyword SERP pipeline and analyse results. Collects organic
  search rankings across countries via Zyte /search API, then surfaces
  competitive visibility, rank scores, and geographic spread from the CSV output.
argument-hint: "[run|analyze] [optional: domain for spotlight]"
allowed-tools: Bash, Read
---

# Zyte Keyword SERP Utility

**Project path:** `/Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter`

---

## Routing

Read `$ARGUMENTS` (trimmed):

- Starts with `run` → **Run mode**
- Starts with `analyze` or `analyse` → **Analyze mode** (remainder of args is optional domain)
- Empty → Ask the user:

  > What would you like to do?
  > 1. Run a fresh keyword search
  > 2. Analyse existing results
  > 3. Both (run, then analyse)

  Branch accordingly.

---

## Run mode

Collect inputs one at a time. Do not start the pipeline until all inputs are confirmed.

### 1 — Keywords

Ask:
> What keywords do you want to search? Enter one per line or comma-separated.

- Require at least one. Strip whitespace. Parse both comma-separated and newline-separated input.

### 2 — Countries

Show the available codes in a readable block:

```
US  GB  DE  FR  ES  IT  NL  PL  SE  NO
DK  FI  PT  BE  CH  AT  CA  AU  IN  JP
KR  SG  BR  MX  AR  ZA  NG  AE  IL  TR
```

Ask:
> Which countries? Enter codes separated by commas (e.g. US, DE, JP), or press enter for all 30.

- Default: all 30 if the user presses enter.
- Validate: reject any code not in the list above, and ask again.

### 3 — Zyte API key

Check whether `ZYTE_API_KEY` is already set in `PROJECT/.env`:
```bash
grep -s "^ZYTE_API_KEY=" /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter/.env
```

- If found and non-empty, say: "API key found in .env — press enter to keep it, or paste a new one."
- If not found, ask: "Enter your Zyte API key:"

### 4 — Search engine

Check whether `SEARCH_ENGINE_DOMAIN` is already set in `.env`. If yes, show its current value.

If a domain is already set in `.env`, show it as the current value.

Ask:
> Which search engine domain would you like to query? (press enter to keep current, or type a domain)

Accept any domain string the user enters. After they confirm and the pipeline runs, if the API returns a "Domain Not Supported" error, surface this message:
> That domain isn't available on your plan. Contact Zyte support at zyte.com/contact to find out which search engine domains are supported.

### 5 — Max results

Ask:
> How many results per keyword/country? Must be a multiple of 10 (10–100). Press enter for default (10).

- Validate: must be one of 10, 20, 30, 40, 50, 60, 70, 80, 90, 100.
- Default: 10.

### 6 — Confirm

Show a summary before running:

```
Keywords  : [k1], [k2], ...
Countries : [list] (or "all 30")
Engine    : [domain]
Results   : [N] per keyword/country
Total API calls: [keywords × countries]
```

Ask: "Proceed? [y/n]"

If no, return to step 1 (or ask which input to change).

### 7 — Write .env and run

Write the API key and domain to `.env` using Python's `dotenv`:

```bash
cd /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter && python3 -c "
from dotenv import set_key
set_key('.env', 'ZYTE_API_KEY', '<KEY>')
set_key('.env', 'SEARCH_ENGINE_DOMAIN', '<DOMAIN>')
"
```

Build and run the pipeline command:

```bash
cd /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter && python3 -u pipeline.py \
  --queries <keywords...> \
  --countries <codes...> \
  --max-results <N> \
  --output output/results.csv
```

If "all 30 countries" was selected, omit `--countries` (let the pipeline use its default).

Stream output to the user as it arrives. Do not buffer.

### 8 — Report

After the pipeline finishes:

```bash
cd /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter && python3 - <<'EOF'
import pandas as pd
df = pd.read_csv("output/results.csv")
print(f"Rows written   : {len(df)}")
print(f"Unique domains : {df['domain'].nunique()}")
print(f"Queries run    : {df['query'].nunique()}")
print(f"Countries hit  : {df['country_code'].nunique()}")
EOF
```

Report these stats and the path to `output/results.csv`.

---

## Analyze mode

Parse `$ARGUMENTS` after the `analyze` keyword — if a domain name is present (e.g. `analyze zyte.com`), capture it for the spotlight analysis.

Check that the CSV exists:
```bash
test -f /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter/output/results.csv
```

If not, say: "No results file found. Run `/zyte-serp run` first."

Run all analyses in one Python block:

```bash
cd /Users/stark/projects/zyte/tableau/project_01_serp_atlas_starter && python3 - <<'PYEOF'
import pandas as pd, sys

df = pd.read_csv("output/results.csv")
domain_arg = sys.argv[1] if len(sys.argv) > 1 else None

print(f"\n{'='*60}")
print(f"Dataset: {len(df):,} results | {df['domain'].nunique()} unique domains | "
      f"{df['query'].nunique()} queries | {df['country_code'].nunique()} countries")
print(f"Run timestamp: {df['fetched_at'].iloc[0]}")
print('='*60)

# 1. Top domains by total appearances
print("\n## Top 10 domains by total appearances\n")
top = df['domain'].value_counts().head(10).reset_index()
top.columns = ['domain', 'appearances']
print(top.to_string(index=False))

# 2. Visibility score: rank 1=10pts, rank 2=9pts … rank 10=1pt
df['score'] = df['rank'].apply(lambda r: max(0, 11 - int(r)) if pd.notna(r) else 0)
vis = df.groupby('domain')['score'].sum().sort_values(ascending=False).head(10).reset_index()
vis.columns = ['domain', 'visibility_score']
print("\n## Top 10 domains by visibility score (rank 1=10pts … rank 10=1pt)\n")
print(vis.to_string(index=False))

# 3. Top domain per query
print("\n## Most frequent domain per query\n")
for query, grp in df.groupby('query'):
    vc = grp['domain'].value_counts()
    print(f"  {query!r:40s}  →  {vc.index[0]}  ({vc.iloc[0]} appearances)")

# 4. Geographic spread of top-10 domains
top10 = df['domain'].value_counts().head(10).index
geo = (df[df['domain'].isin(top10)]
       .groupby('domain')['country_code'].nunique()
       .sort_values(ascending=False)
       .reset_index())
geo.columns = ['domain', 'countries']
print("\n## Geographic spread of top 10 domains\n")
print(geo.to_string(index=False))

# 5. Domain spotlight (optional)
if domain_arg:
    sub = (df[df['domain'] == domain_arg][['query', 'country_name', 'rank']]
           .sort_values(['query', 'rank']))
    print(f"\n## Spotlight: {domain_arg}\n")
    if sub.empty:
        print(f"  No results found for '{domain_arg}'.")
    else:
        print(sub.to_string(index=False))
PYEOF
```

Pass the spotlight domain as an argument if one was given:
```bash
python3 - <domain_arg> <<'PYEOF'
...
PYEOF
```

After presenting all tables, ask:
> Would you like a spotlight on a specific domain? Enter a domain (e.g. zyte.com) or press enter to skip.

If the user enters a domain, re-run with that domain as `domain_arg`.
