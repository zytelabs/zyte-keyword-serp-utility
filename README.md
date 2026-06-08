# Zyte Keyword SERP Utility

Collect organic search rankings across multiple countries for any set of keywords and export them to CSV. Uses the [Zyte `/search` API](https://docs.zyte.com/zyte-api/usage/search/index.html) with country-level geo-targeting — no proxy setup required.

Typical use cases: competitor visibility tracking, SERP ownership analysis, keyword ranking by market.

---

## Using the Claude Code skill (recommended)

If you use [Claude Code](https://claude.ai/code), the easiest way to run and analyse data is via the built-in skill. It handles setup, configuration, and analysis interactively — no manual file editing needed.

**Install the skill** by copying `skill/SKILL.md` to your Claude skills directory:

```bash
mkdir -p ~/.claude/skills/zyte-serp
cp skill/SKILL.md ~/.claude/skills/zyte-serp/SKILL.md
```

**Invoke it** from any Claude Code session:

```
/zyte-serp
```

The skill has three modes:

| Command | What it does |
|---|---|
| `/zyte-serp run` | Interactive setup wizard — collects keywords, countries, API key, search engine domain, and result count, then runs the pipeline |
| `/zyte-serp analyze` | Loads `output/results.csv` and produces competitive analysis tables: top domains, visibility scores, geographic spread |
| `/zyte-serp analyze domain.com` | Same as above, plus a spotlight table showing that domain's rank across every query/country |
| `/zyte-serp` | Prompts you to choose run, analyze, or both |

The skill stores your API key and search engine domain in `.env` so you only need to enter them once.

---

## Manual setup (Python pipeline)

Use this path if you prefer to run the pipeline directly or want to integrate it into your own workflow.

### Prerequisites

- Python 3.9 or later
- A Zyte API key — sign up at [zyte.com](https://www.zyte.com/) and copy the key from your account dashboard
- `pip` (comes with Python)

### 1. Clone the repo

```bash
git clone https://github.com/zytelabs/zyte-keyword-serp-utility.git
cd zyte-keyword-serp-utility
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

This installs `zyte-api` (the async Zyte client), `pandas` (for downstream data work), and `python-dotenv` (reads your `.env` file).

### 3. Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and set the three variables:

```
ZYTE_API_KEY=your_zyte_api_key_here
SEARCH_ENGINE_DOMAIN=your_search_engine_domain_here
MAX_RESULTS=10
```

- `ZYTE_API_KEY` — paste your key from the Zyte dashboard
- `SEARCH_ENGINE_DOMAIN` — the search engine domain to query; contact [Zyte support](https://www.zyte.com/contact/) to confirm which domains are available on your plan
- `MAX_RESULTS` — results per query/country combination; must be a multiple of 10 (10, 20, … up to 100)

### 4. Configure your queries and countries

Open `config.py` and edit the two lists at the top:

```python
QUERIES = [
    "your first search query here",
    "your second search query here",
]
```

The `COUNTRIES` list contains 30 entries by default. Each entry is a tuple of `(ISO 3166-1 alpha-2 code, display name)`. Remove countries you don't need, or add new ones:

```python
COUNTRIES = [
    ("US", "United States"),
    ("DE", "Germany"),
    # add or remove as needed
]
```

### 5. Run

```bash
python pipeline.py
```

Progress is printed as results arrive:

```
[1/60] 'keyword one' — United States
[2/60] 'keyword one' — Germany
...
[60/60] 'keyword two' — Turkey

Done. Output: output/results.csv
```

Results are written to `output/results.csv` incrementally — each batch is flushed to disk immediately, so if the run is interrupted you keep everything collected so far.

### CLI flags

```bash
# Override queries without editing config.py
python pipeline.py --queries "term one" "term two"

# Restrict to specific countries
python pipeline.py --countries US DE SG

# Set result count (multiple of 10)
python pipeline.py --max-results 20

# Write to a custom output path
python pipeline.py --output data/my_run.csv
```

---

## Output

`output/results.csv` — one row per organic result:

| Column | Description |
|---|---|
| `query` | The search query |
| `country_code` | Two-letter country code (e.g. `US`, `DE`) |
| `country_name` | Full country name |
| `rank` | Position in results (`1` = top) |
| `domain` | Result domain (e.g. `example.com`) |
| `title` | Page title as shown in the result |
| `snippet` | Description text shown in the result |
| `url` | Full URL of the result |
| `fetched_at` | UTC timestamp of when the run started |

All results from a single run share the same `fetched_at` timestamp, making it easy to group by run when appending data over time.

---

## Runtime estimate

The pipeline runs up to 15 requests concurrently. A 2-query × 30-country grid (60 requests) typically completes in under a minute. A 10-query × 30-country grid (300 requests) takes 3–5 minutes depending on network latency and API response times.

---

## Notes

- `MAX_RESULTS` must be a multiple of 10. Passing `15` or `3` will return a 400 error from the API.
- The `output/` directory is gitignored — your results won't be committed accidentally.
- Occasional 500 errors from the API on specific country/query combinations are transient. The pipeline logs them and continues; re-run to fill gaps.
- The `queryParameters` block uses `style: engineSpecific` with `gl=` for country targeting. This is a requirement of the Zyte API — omitting `style` returns a 400 error.
- Not all search engine domains are supported. Contact [Zyte support](https://www.zyte.com/contact/) to confirm which domains are available on your plan.
