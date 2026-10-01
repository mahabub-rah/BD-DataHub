# BD DataHub

> **Find Bangladesh data in one place.**
> Discover → Verify → Access → Cite

BD DataHub is a searchable catalog of publicly available datasets about Bangladesh.
It does **not** host or redistribute data. It stores standardized **metadata** about each
dataset and links to the **original publisher**: ministries, departments, Bangladesh Bank,
statutory bodies, and international organizations with Bangladesh-specific data.

## Features

| Area | What you get |
|---|---|
| **Discover** | Full-text search (SQLite FTS5, BM25 ranking) with English↔Bangla synonyms and prefix matching. Natural-language queries are understood (`monthly rainfall csv 2015-2020` → frequency, format and year filters), and filters are relaxed automatically when they would return nothing. Faceted filters cover category/subcategory, publisher, format, machine-readable, update frequency, geographic level and coverage years. |
| **Organize** | 20 standard categories with extensible subcategories. Aliases map synonyms onto canonical subcategories (e.g. *CPI* → *Inflation & Prices*). Controlled vocabularies are used for formats, levels and frequencies. |
| **Sources** | The homepage separates **Bangladesh official data sources** (ministries, departments, Bangladesh Bank, statutory bodies) from **international data sources**, with counts and a link to each filtered list (`/datasets?source_type=official` / `international`). |
| **Evidence** | Every record stores a verification status, date, verifier, evidence URL and evidence note in the catalog data. Seed records were only added after loading the publisher's page. |
| **Access** | One click to the source page or direct file. Publisher pages show every organization's datasets. |
| **Monitor** | Link checker (`python -m app.monitor`) that respects robots.txt, sends a descriptive User-Agent, throttles per host and reads at most 2 MB per page. It detects broken links (after 3 consecutive failures) and **changes** (new or removed documents on a source page). |
| **Cite** | APA 7, MLA 9, Chicago, Harvard, BibTeX and RIS, on every page. |
| **Search engines** | schema.org `Dataset` JSON-LD on each page (for Google Dataset Search). |
| **Harvest** | `python -m app.harvest hdx` imports Bangladesh datasets from the Humanitarian Data Exchange CKAN API as **unpublished drafts** (hidden from the site unless run with `--publish`). `python -m app.harvest worldbank` does the same for the World Bank Indicators API: one record per World Bank source database (Gender Statistics, International Debt Statistics, ...), kept only if a live API request returns Bangladesh values. That request becomes the record's evidence, and `--export-seed FILE` writes the records as a seed file. `seed/sources/worldbank.json` was built this way. |
| **Recommend** | "Related datasets" are scored by shared subcategories, categories, tags and publisher. |
| **Research papers** | `/papers` lists research about Bangladesh with full-text search over titles, authors, abstracts, venues and topics, filters for research category, topic, journal or venue, publication years and open access, and sorting by best match, citations or date. Each `/papers/{id}` page shows the abstract (when OpenAlex has one), authors, venue, DOI and links to the publisher's page and any open-access copy, plus APA, MLA, BibTeX and RIS citations. See [Research papers](#research-papers). |
| **Research by category** | **Research** in the site menu opens `/research`: an index of the catalogue's categories with each one's paper count, then the most-cited and the newest papers of every category that has any. Each `/research/{category}` page lists that category's papers with filters for publication years and open access, sorting by citations or date, and a "Data on this topic" list of datasets in the same category. Dataset category pages (`/datasets?category=…`) show the most-cited papers of that category under "Research on this topic"; a subcategory shows its parent category's papers. See [How papers get categories](#how-papers-get-categories). |
| **Search everything** | `/search?q=…` runs one query over both catalogues and shows the top datasets and the top papers, each with a link to the full results. |

## Run locally (FastAPI + Uvicorn)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload     # http://127.0.0.1:8000
```

Every start syncs the database with `seed/`: a new database gets the whole catalog and the papers,
and an existing one picks up whatever seed files changed since the last start (unchanged files are
skipped, so a normal restart takes a fraction of a second). **After pulling new seed data, just
restart the server.** Records that are not in the seed, such as harvested drafts, link-check results
and view counts, are never deleted or overwritten. If a seed file is malformed, the site still starts,
logs a warning, and tries that file again on the next start.

| URL | |
|---|---|
| http://127.0.0.1:8000 | Homepage & search |

### Commands

```bash
python -m app.seed [--reset]                 # force a full load of seed/ now (normally a restart is enough)
python -m app.monitor [--stale-hours 24]     # check source links; schedule this daily
python -m app.harvest hdx [--limit 50]       # import HDX Bangladesh datasets as review drafts
python -m app.harvest worldbank [--limit N] [--export-seed seed/sources/worldbank.json]
                                             # World Bank source databases with Bangladesh data, as review drafts
python -m app.papers harvest [--limit N] [--out DIR] [--fresh]   # rebuild seed/papers/*.json from OpenAlex
python -m app.papers fill-categories [--target N] [--dir DIR]    # add papers to thin research categories
python -m app.papers enrich-topics [--dir DIR]                   # add OpenAlex subfield/field to existing seed papers
```

## Research papers

The papers catalogue holds **metadata only**, taken from the [OpenAlex](https://openalex.org) `/works` API
(OpenAlex metadata is CC0). BD DataHub stores no full text: each paper links to its DOI, the
publisher's page and, where OpenAlex knows one, an open-access copy. Nothing is written by hand;
fields the API does not return stay empty, and abstracts are rebuilt from OpenAlex's abstract index
only when it has one.

**Selection.** Every paper names Bangladesh in its title or abstract. `seed/papers/` holds:

- `most-cited.json`: the 3,000 most-cited such works.
- `recent.json`: 1,000 works published from 1 January 2024 up to the harvest date, the most-cited of
  each year in equal shares, excluding works already in the most-cited set.
- `by-category.json` (written by `fill-categories`, below): extra papers for research categories that
  the two files above leave thin.

All are deduplicated by OpenAlex ID and DOI. Placeholder author strings (e.g. "Corresponding authors",
"Anonymous") are dropped. Each file records the queries used, the harvest date and the selection rule.
The site loads them on every start when they have changed (or `python -m app.seed` loads everything now).

**Refreshing.** `python -m app.papers harvest` fetches the works again and rewrites both files:

| Option | Effect |
|---|---|
| `--limit N` | Size of the most-cited set (default 3,000); the recent set is then a third of it. |
| `--out DIR` | Write the files somewhere other than `seed/papers/`. |
| `--fresh` | Ignore a saved partial harvest and start over. |

OpenAlex meters usage per day (about 1,000 credits without a key; each search page costs 10), so the
harvester keeps to at most four requests a second and pages through year slices only as far as needed.
If the daily credits run out, it still writes the papers collected so far, saves its place in
`data/papers_harvest_state.json` (or next to `--out` for test runs), and continues from there when you run
the same command after the limit resets.

### How papers get categories

Papers use the same top-level categories as the dataset catalogue. They are placed by **fixed lookup
tables over OpenAlex's own topic hierarchy** (topic → subfield → field), defined in `app/papers.py`. No paper
is classified by hand, and no text model or machine learning is involved. For each of a paper's OpenAlex
topics, primary topic first:

1. `TOPIC_RULES`: word patterns matched against the topic's *name* (not the paper's text), for themes that
   cut across subfields such as poverty, trade, climate or education;
2. then `SUBFIELD_MAP` for the topic's subfield, or else `FIELD_MAP` for its field.

A paper can belong to several categories, most relevant first. "Other" is used only when nothing matches.
The topic hierarchy comes from each paper's `topic_tree` in the seed files. `enrich-topics` adds it to
older seed papers that lack it, with one cheap OpenAlex list request per 100 papers.

**Changing the mapping.** Edit the tables in `app/papers.py`, bump `MAPPING_VERSION`, and restart the
app. The startup sync fingerprints the paper seed files, `categories.json` and `MAPPING_VERSION`; when
any of them changes, it reloads the papers and rebuilds their categories (`python -m app.seed` does the
same at once).

### Filling thin categories

Some categories get few papers from the most-cited and recent sets. `python -m app.papers fill-categories`
tops up every category that has fewer than `--target` papers in the other seed files. For each thin
category it searches exactly the OpenAlex topics the tables above map to that category, together with
the same Bangladesh title/abstract search, most-cited first. It keeps only works that name Bangladesh in
the title or abstract, map to that category through their own topics, and are not already in another
seed file. The result is written to `seed/papers/by-category.json`, which records the queries, the
categories filled, any category whose available works ran out before the target ("ceilings"), and the
`MAPPING_VERSION` used.

| Option | Effect |
|---|---|
| `--target N` | Fill categories up to N papers each (default 100). |
| `--dir DIR` | Seed folder to read and write (default `seed/papers/`). |

It shares the harvester's daily credit budget and resume behaviour: if it stops early, it writes what it
has and keeps its state (in `data/papers_harvest_state.json`, or `DIR/.fill_state.json` with `--dir`), so
the same command continues after the limit resets.

## Configuration (optional)

No configuration is required: every setting has a default. To override one, set it as an
environment variable or put it in a `.env` file in the project root.

| Variable | Purpose |
|---|---|
| `BDH_DATABASE` | SQLite path (default `data/bd_data_hub.db`). |
| `BDH_MONITOR_CONCURRENCY`, `BDH_MONITOR_TIMEOUT`, `BDH_MONITOR_HOST_DELAY` | Link-checker tuning. |
| `BDH_REFRESH_COOLDOWN_HOURS` | Minimum hours between checks started from the homepage "Check sources now" button (default 6). |
| `BDH_ALLOWED_HOSTS` | Comma-separated host names the site answers to (e.g. `bd-data-hub.onrender.com`). Unset allows any host. |
| `BDH_OPENALEX_MAILTO` | Contact e-mail sent to OpenAlex by the `python -m app.papers` commands (OpenAlex's "polite pool"). Omitted when unset. |

## Deploy for free on Render

The repository includes a [`render.yaml`](render.yaml) Blueprint for Render's **free** web service.

1. Push this project to a GitHub repository. `data/*.db` and `.venv/` are already in `.gitignore`.
2. On [render.com](https://render.com), sign in with GitHub and choose **New → Blueprint**. Pick the repository and Render reads `render.yaml`.
3. Click **Apply**. The first build installs `requirements.txt` and starts
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers --forwarded-allow-ips="*"`.
4. When it is live, open **Environment** and set `BDH_ALLOWED_HOSTS` to the address Render gave you (for example `bd-data-hub.onrender.com`).

Free-plan behaviour to expect:

- **No persistent disk.** On every start the app rebuilds the SQLite database from `seed/`, so the catalog is always the seed catalog. Link-check results and view counts reset on restart or redeploy. To change the catalog, edit `seed/sources/*.json`, commit and push, and Render redeploys automatically.
- **Sleeps when idle.** After 15 minutes without visitors, the first request takes about 30–60 seconds while the service wakes up.
- **Keep one worker.** The "Check sources now" button allows one background run per process.

Serverless hosts with a read-only file system (e.g. Vercel) are not supported: the app writes to SQLite at runtime.

## Seed catalog & verification policy

`seed/sources/*.json` holds the initial catalog, grouped by sector (economy, governance,
environment, social, portals), plus `worldbank.json` from the World Bank harvester. The format is
documented in [`seed/SEED_SPEC.md`](seed/SEED_SPEC.md).

**No dataset was fabricated.** Every seed entry was added only after the publisher's page was
loaded on 27 September 2026 and shown to provide the dataset. Each entry records the
`evidence_url`, an `evidence_note` describing what was seen, and `checked_at`. The loader
refuses entries without evidence. Fields that could not be confirmed (licence, some coverage
years) are left empty rather than guessed. Sources that could not be loaded are listed under
`unreachable` in each file instead of being filled in from memory. The `worldbank.json` entries were
checked on 1 October 2026 through the World Bank Indicators API: each one's `evidence_url` is a request
that returned Bangladesh values, and its `evidence_note` also records whether the DataBank page linked as
the source loaded with that database's name.

Records added later through the harvester start as **Not yet verified** until
someone checks the source.

## Project layout

```
app/
  main.py          FastAPI app, middleware, error pages
  config.py        settings from environment / .env
  schema.sql, db.py SQLite schema (FTS5 index) and connections
  models.py        Pydantic validation for datasets and organizations
  repository.py    CRUD, faceted search, stats, recommendations
  nlsearch.py      natural-language query parsing + synonym expansion (EN/BN)
  citation.py      APA / MLA / Chicago / Harvard / BibTeX / RIS (datasets and papers)
  monitor.py       polite link checker & change detection
  preview.py       on-demand first-rows preview of CSV/JSON files
  harvest.py       harvesters: CKAN (HDX) and the World Bank Indicators API
  papers.py        OpenAlex papers harvester, topic → category mapping, papers search
  seed.py          taxonomy + seed loader
  routers/         web.py (dataset pages), papers.py (/papers, /papers/{id}, /research, /research/{category}, /search)
  templates/, static/
seed/              categories.json, SEED_SPEC.md, sources/*.json, papers/*.json (OpenAlex)
render.yaml        Render Blueprint (free web service)
.python-version    Python version pin
```

## Roadmap

- Semantic / LLM-assisted natural-language search and "ask the catalog"
- More harvesters (BBS/ministry sitemaps) with review queues
- Standardized access layer: tidy CSV/JSON mirrors where licences permit
- Bangla-language interface
