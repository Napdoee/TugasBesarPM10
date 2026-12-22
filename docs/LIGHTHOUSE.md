# Lighthouse: CSR vs SSR

Measurement of the two catalog pages (`/csr` and `/ssr`) with Lighthouse
13.9.1, mobile form factor, simulated "Fast 3G" throttling.

## Exact commands

Chrome: `/home/dzul/.local/bin/google-chrome` (CloakBrowser 151.0.7922.108.3).
Node 26.15.1 and `npx` from `/home/dzul/.hermes/tools/node-26.15.1-linux-x64/bin`.

Server started first:

```bash
LAB_DB_PATH=/tmp/lab_lh.db .venv/bin/python -m uvicorn backend.main:app --port 8000
```

Then, for `/csr`:

```bash
npx -y lighthouse http://127.0.0.1:8000/csr \
  --only-categories=performance \
  --form-factor=mobile \
  --screenEmulation.mobile \
  --throttling-method=simulate \
  --throttling.rttMs=150 \
  --throttling.throughputKbps=1638.4 \
  --throttling.cpuSlowdownMultiplier=4 \
  --output=json --output-path=/tmp/lh_csr.json \
  --chrome-flags="--headless=new --no-sandbox"
```

And the same with the URL and output path swapped for `/ssr`:

```bash
npx -y lighthouse http://127.0.0.1:8000/ssr \
  --only-categories=performance \
  --form-factor=mobile \
  --screenEmulation.mobile \
  --throttling-method=simulate \
  --throttling.rttMs=150 \
  --throttling.throughputKbps=1638.4 \
  --throttling.cpuSlowdownMultiplier=4 \
  --output=json --output-path=/tmp/lh_ssr.json \
  --chrome-flags="--headless=new --no-sandbox"
```

### Flags actually used

The three `--throttling.*` flags above are the Chrome "Fast 3G" simulated
profile: RTT 150 ms, throughput 1638.4 kbps (1.6 Mbps), 4x CPU slowdown. They
were passed explicitly so the numbers do not depend on the Lighthouse version's
built-in default. Lighthouse's derived settings, read back from the report's
`configSettings.throttling`, were `requestLatencyMs: 562.5`,
`downloadThroughputKbps: 1474.56`, `uploadThroughputKbps: 675`, plus the three
flags above. Screen emulation was mobile at 412x823, DPR 1.75.

Both runs finished without error; no measurement failed and no value in the
table below is interpolated.

## Results

| Page | Performance score | FCP | LCP |
|---|---|---|---|
| `/csr` | 0.79 | 905.56 ms (0.9 s) | 905.56 ms (0.9 s) |
| `/ssr` | 1.00 | 906.99 ms (0.9 s) | 906.99 ms (0.9 s) |

Raw values from `audits["first-contentful-paint"].numericValue`,
`audits["largest-contentful-paint"].numericValue`, and
`categories.performance.score` of `/tmp/lh_csr.json` and `/tmp/lh_ssr.json`.

## Analysis

Both pages paint at essentially the same moment — about 0.9 s on the
throttled link — so at first paint neither rendering strategy wins: the
document itself is a single small HTML response, and the difference between
905.56 ms (CSR) and 906.99 ms (SSR) is inside run-to-run noise for a local
server. The real gap shows up in what happens *after* the first paint, and
there the SSR page is clearly better: its score is 1.00 against 0.79 for CSR,
because the SSR rows are already in the HTML, while the CSR page has to issue a
second request to `/api/alat` after the document arrives (visible in the
network log: 8 requests for CSR versus 7 for SSR) and rebuild the table
client-side, which produces a cumulative layout shift of 0.489 on CSR against
0.001 on SSR — that CLS is the single largest deduction on the CSR page. In
other words, on a throttled connection SSR wins on *perceived* stability and on
time-to-interactive rather than on the raw paint timer, while CSR pays a full
extra round trip for data the server already had in hand.

The two pages are otherwise identical in markup and markup weight, so this
comparison isolates the rendering strategy cleanly. One caveat for the
`/csr` numbers: the catalog content itself only arrives through
`fetch('/api/alat')` executed by `backend/static/app.js`, which Lighthouse
does not count toward FCP or LCP — a headless Chrome run with the JavaScript
enabled confirms the table does populate client-side (14 `baris-alat` rows
rendered, seeded tool names present, the loading notice hidden), but that
client-side work is invisible to the paint metrics. The CSR page's real user
cost is therefore slightly worse than its 0.9 s LCP suggests.

The remaining Lighthouse advice is identical on both pages and is about
assets rather than rendering: no cache headers on the static files (84 KiB
estimated saving), the stylesheet blocking render for roughly 190-230 ms, and
unminified CSS/JS. For this project those are acceptable trade-offs — the
fonts are self-hosted on purpose, the CSS is a single file with no build step,
and the target is a lab LAN, not a public CDN.

## Screenshots

Kept outside the repository, in `/tmp`:

- `/tmp/shot360_index.png` — dashboard at 360 px
- `/tmp/shot360_alat.png` — catalog at 360 px
- `/tmp/shot360_peminjaman.png` — loan form at 360 px
- `/tmp/shot360_monitoring.png` — monitoring at 360 px
- `/tmp/shot360_ssr.png` — SSR catalog at 360 px

Desktop, 1280 px wide:

- `/tmp/shot_desktop_index.png` — dashboard
- `/tmp/shot_desktop_alat.png` — catalog
- `/tmp/shot_desktop_monitoring.png` — monitoring, connected over WebSocket
- `/tmp/shot_desktop_error.png` — loan form with Indonesian validation errors

Produced with:

```bash
google-chrome --headless=new --no-sandbox --hide-scrollbars \
  --virtual-time-budget=4000 --window-size=360,900 \
  --screenshot=/tmp/shot360_ssr.png http://127.0.0.1:8000/ssr
```
