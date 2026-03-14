# Task Mining

Local, privacy-first desktop activity mining application. Captures user interactions at the OS level, segments them into task episodes, discovers process models using process mining algorithms, and ranks automation candidates by ROI.

Functionally equivalent to UiPath Task Mining for a single-user knowledge worker context — all data stays on your machine.

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Recorder   │───▶│  Processor  │───▶│  Discovery   │───▶│  Ranking    │───▶│  Dashboard  │
│  (Layer 1)  │    │  (Layer 2)  │    │  (Layer 3)   │    │  (Layer 4)  │    │  (Layer 5)  │
│             │    │             │    │              │    │             │    │             │
│ pynput      │    │ Segmenter   │    │ pm4py        │    │ ROI scoring │    │ FastAPI     │
│ pyobjc      │    │ Embeddings  │    │ Alpha/Ind/   │    │ freq × dur  │    │ React + TS  │
│ mss         │    │ HDBSCAN     │    │   Heuristics │    │ / complexity│    │ Tailwind    │
│ SQLite      │    │ Ollama LLM  │    │ Conformance  │    │             │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

**Data flow:** Raw events (clicks, keystrokes, focus changes, scroll) → Task episodes → Process models (Petri nets, DFGs) → Automation candidates ranked by ROI → Web dashboard.

## Prerequisites

- **Python 3.11–3.13** (3.14 not yet supported)
- **Node.js 18+** (for frontend development only)
- **Graphviz** — required for process map rendering
- **Ollama** — optional, for AI-generated task descriptions

```bash
# Install Graphviz
brew install graphviz

# Install Ollama (optional — task labels will use fallback if unavailable)
# Download from https://ollama.com, then:
ollama pull llama3.2
# or use the helper script:
./scripts/install_ollama_model.sh
```

## Installation

```bash
# Clone and enter the project
cd tasking-mining

# Create virtual environment with Python 3.13
python3.13 -m venv .venv
source .venv/bin/activate

# Install the package and all dependencies
pip install -e ".[dev]"

# Initialise the database
taskmining init-db

# Check macOS permissions
taskmining check-permissions
```

### macOS Permissions

The recorder requires these permissions (granted via System Settings > Privacy & Security):

| Permission | Required For | What Happens Without It |
|---|---|---|
| **Input Monitoring** | Keyboard and mouse capture | Recorder cannot start |
| **Accessibility** | UI element labels (button names, etc.) | Events record coordinates only, no element descriptions |
| **Screen Recording** | Periodic screenshots | Screenshots disabled, all other recording works |

Add your terminal app (Terminal.app, iTerm2, VS Code terminal, etc.) to each permission list.

## Quick Start

```bash
source .venv/bin/activate

# Option 1: Use demo data (no recording needed)
python scripts/seed_demo_data.py 3     # Generate 3 days of synthetic activity
taskmining serve                        # Open http://127.0.0.1:8000

# Option 2: Record real activity
taskmining record start                 # Start recording in background
# ... use your computer normally ...
taskmining record stop                  # Stop recording
taskmining process --days-back 1        # Process today's events into episodes
taskmining rank                         # Rank automation candidates
taskmining serve                        # Open the dashboard
```

## CLI Reference

All commands are available via `taskmining <command>`. Run `taskmining --help` for the full list.

### Recording

```bash
# Start recording (background by default)
taskmining record start

# Start recording in foreground (Ctrl+C to stop)
taskmining record start --no-background

# Check if recorder is running
taskmining record status

# Stop recording
taskmining record stop
```

The recorder captures:
- **Keyboard events** — modifier keys and special keys only (character keys are anonymised to `*` by default)
- **Mouse clicks** — position, active window, UI element label, browser URL
- **Scroll events** — batched to reduce noise
- **Focus changes** — application switches with window titles
- **Screenshots** — periodic JPEG captures (every 30s by default)

Storage growth is approximately **5–15 MB per day** of active use.

### Processing

```bash
# Process yesterday's events into task episodes
taskmining process

# Process the last 7 days
taskmining process --days-back 7

# Skip embedding computation (faster, but no clustering)
taskmining process --skip-embeddings

# Skip LLM labelling (no Ollama needed)
taskmining process --skip-labelling
```

Processing pipeline:
1. **Segmentation** — splits raw events into episodes using a 90-second gap threshold and application focus changes
2. **Embedding** — computes sentence-transformer embeddings from window titles for semantic similarity
3. **Clustering** — groups similar episodes using HDBSCAN (requires 20+ episodes)
4. **Labelling** — generates human-readable task descriptions via Ollama (falls back to app name if unavailable)

### Ranking

```bash
# Rank automation candidates (default: 30-day lookback)
taskmining rank

# Custom lookback period
taskmining rank --lookback-days 14
```

The ROI formula: `(frequency_per_week × avg_duration_minutes) / complexity`

Where:
- **Frequency** — how often the task occurs per week
- **Duration** — average time spent on the task
- **Complexity** — average number of steps (lower = easier to automate)
- **Variance** — standard deviation of duration (high variance = strong automation signal)

### Dashboard

```bash
# Start the web dashboard
taskmining serve

# Custom host/port
taskmining serve --host 0.0.0.0 --port 3000

# Development mode with auto-reload
taskmining serve --reload
```

The dashboard at `http://127.0.0.1:8000` has four pages:

| Page | What It Shows |
|---|---|
| **Dashboard** | Summary stats, recorder controls, recent episodes, top automation candidate |
| **Timeline** | Chronological list of task episodes with expandable raw event detail |
| **Processes** | Process model discovery (Inductive/Alpha/Heuristics miners), SVG process maps, conformance checking, variant analysis |
| **Candidates** | Automation backlog ranked by ROI with bar chart and sortable table |

### Maintenance

```bash
# Delete data older than 90 days (events, episodes, and screenshots)
taskmining prune

# Custom retention period
taskmining prune --older-than-days 30

# Check macOS permissions and dependency status
taskmining check-permissions
```

### Auto-Start on Login

```bash
# Install LaunchAgent (starts recorder automatically on login)
taskmining install

# Remove LaunchAgent
taskmining uninstall
```

## Configuration

All settings are configurable via environment variables or a `.env` file in the project root. Copy `.env.example` to get started:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `DB_PATH` | `data/taskmining.db` | SQLite database location |
| `SCREENSHOT_DIR` | `data/screenshots` | Screenshot storage directory |
| `SCREENSHOT_INTERVAL_SEC` | `30` | Seconds between screenshots |
| `GAP_THRESHOLD_SEC` | `90` | Seconds of inactivity before splitting episodes |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.2` | Ollama model for task labelling |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformer model for embeddings |
| `ANONYMISE_KEYSTROKES` | `true` | Replace typed characters with `*` |
| `BLOCKED_APPS` | `[]` | JSON list of app names to never record (e.g. `["1Password"]`) |
| `RETENTION_DAYS` | `90` | Default retention period for `prune` command |

## API

The FastAPI backend serves a REST API at `http://127.0.0.1:8000/api/`. Interactive docs are available at `/docs`.

| Endpoint | Method | Description |
|---|---|---|
| `/api/stats` | GET | Dashboard summary statistics |
| `/api/events` | GET | Query raw events (filterable by date, app, event type) |
| `/api/episodes` | GET | List task episodes (filterable by date, app, cluster) |
| `/api/episodes/{id}` | GET | Episode detail with all raw events |
| `/api/candidates` | GET | Automation candidates ranked by ROI |
| `/api/candidates/refresh` | POST | Recompute rankings |
| `/api/processes` | GET | List discovered process models |
| `/api/processes/discover` | POST | Run process discovery (specify miner type) |
| `/api/processes/{id}/svg` | GET | Get process map as SVG |
| `/api/processes/{id}/variants` | GET | Process variant analysis |
| `/api/processes/{id}/conformance` | GET | Conformance fitness scores |
| `/api/recorder/status` | GET | Recorder running status |
| `/api/recorder/start` | POST | Start recorder |
| `/api/recorder/stop` | POST | Stop recorder |
| `/api/processing/run` | POST | Trigger event processing |
| `/api/processing/{job_id}/status` | GET | Processing job status |

## Frontend Development

The frontend is a React + TypeScript + Tailwind app built with Vite.

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev

# Build for production (outputs to src/taskmining/static/)
npm run build
```

During development, run `taskmining serve` in one terminal and `npm run dev` in another. The Vite dev server at `localhost:5173` proxies API calls to the FastAPI backend.

## Testing

```bash
source .venv/bin/activate

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test module
pytest tests/processor/test_segmenter.py

# Run with timeout protection
pip install pytest-timeout
pytest --timeout=30

# TypeScript type check
cd frontend && npx tsc --noEmit
```

52 tests covering: event buffer, privacy filters, event segmentation, LLM labelling (mocked), clustering, EventLog conversion, ROI formula, and API endpoints.

## Database

SQLite with WAL mode for concurrent read/write access. Tables:

| Table | Purpose |
|---|---|
| `raw_events` | Every captured interaction (click, keystroke, scroll, focus, screenshot) |
| `episodes` | Aggregated task episodes with descriptions and cluster labels |
| `episode_events` | Join table linking episodes to their raw events |
| `automation_candidates` | Ranked automation candidates with ROI scores |
| `process_models` | Discovered process models with serialised Petri nets and SVG |

Schema migrations are managed via Alembic:

```bash
# Generate a new migration after changing models.py
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## Privacy

- All data is stored locally in SQLite — nothing is sent to external services
- Keystrokes are anonymised by default (only modifier/special keys are recorded)
- Apps can be blocklisted via `BLOCKED_APPS` to prevent any recording
- Ollama runs locally — LLM inference happens on your machine
- The embedding model downloads once and runs locally
- Screenshots are stored as local JPEG files
- The `prune` command deletes old data including screenshot files

## Project Structure

```
tasking-mining/
├── src/taskmining/
│   ├── config.py                 # Pydantic settings
│   ├── cli.py                    # Typer CLI
│   ├── db/                       # SQLAlchemy models + engine
│   ├── recorder/                 # Layer 1: pynput, pyobjc, buffer
│   ├── processor/                # Layer 2: segmenter, embeddings, clustering, labeller
│   ├── discovery/                # Layer 3: pm4py miners, DFG, conformance, SVG
│   ├── ranking/                  # Layer 4: signals, ROI, backlog
│   └── api/                      # Layer 5: FastAPI routers + schemas
├── frontend/                     # React + TypeScript + Vite + Tailwind
├── tests/                        # pytest test suite (52 tests)
├── scripts/                      # Demo data seeder, LaunchAgent plist, Ollama setup
├── alembic/                      # Database migrations
├── data/                         # Runtime data (gitignored)
│   ├── taskmining.db
│   └── screenshots/
└── pyproject.toml
```
