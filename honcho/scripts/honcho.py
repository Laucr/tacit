#!/usr/bin/env python3
"""
honcho.py — Unified CLI for the Honcho long-term memory skill.

Routes across recall, remember, and administrative operations against the
self-hosted Honcho v3 API.

Usage:
    python3 honcho.py recall "<query>"              # semantic search (recent fallback)
    python3 honcho.py recall --list                 # list recent memories
    echo '["User prefers uv"]' | python3 honcho.py remember
    python3 honcho.py setup                         # bootstrap Docker Compose sidecar
    python3 honcho.py status                        # health check and stats
    python3 honcho.py session map <name>            # bind active session
    python3 honcho.py session list                  # list all sessions
    python3 honcho.py session show <name>           # show session details
    python3 honcho.py forget <id>                   # delete observation by ID
    python3 honcho.py forget --query <q>            # search observations to delete
    python3 honcho.py forget --session <name>       # wipe observations for a session
    python3 honcho.py config show                   # show connection config
    python3 honcho.py manage <subcommand> [args]    # alias for admin commands
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

_GLOBAL_DEFAULT = os.path.join(os.path.expanduser("~"), ".honcho")
_PROJECT_HONCHO_DIRS = (
    ".honcho",
    os.path.join(".agents", "honcho"),
    os.path.join(".claude", "honcho"),
    os.path.join(".codex", "honcho"),
    os.path.join(".grok", "honcho"),
    os.path.join(".agy", "honcho"),
    os.path.join(".antigravity", "honcho"),
)

DEFAULT_BASE_URL = "http://localhost:8787"
DEFAULT_WORKSPACE = "default"
DEFAULT_OBSERVER = "agent"
DEFAULT_OBSERVED = "user"


def _honcho_dir() -> str:
    """Resolve config from HONCHO_HOME, nearest project honcho/Compose dir, then ~/.honcho."""
    explicit = os.environ.get("HONCHO_HOME", "")
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    home_dir = os.path.abspath(os.path.expanduser("~"))
    current = os.path.abspath(os.getcwd())
    for _ in range(10):
        if current != home_dir:
            for rel in _PROJECT_HONCHO_DIRS:
                candidate = os.path.join(current, rel)
                if os.path.isdir(candidate):
                    return candidate
        if os.path.isfile(os.path.join(current, "docker-compose.yml")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return _GLOBAL_DEFAULT


def _load_dotenv() -> None:
    """Load .env from the resolved Honcho directory without clobbering existing env vars."""
    env_file = os.path.join(_honcho_dir(), ".env")
    if os.path.isfile(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k not in os.environ:
                    os.environ[k] = v


_load_dotenv()


def _base_url() -> str:
    return os.environ.get("HONCHO_BASE_URL", DEFAULT_BASE_URL)


def _workspace() -> str:
    return os.environ.get("HONCHO_WORKSPACE", DEFAULT_WORKSPACE)


def _observer() -> str:
    return os.environ.get("HONCHO_OBSERVER", DEFAULT_OBSERVER)


def _observed() -> str:
    return os.environ.get("HONCHO_OBSERVED", DEFAULT_OBSERVED)


def _session_file() -> str:
    return os.path.join(_honcho_dir(), "session.json")


def get_active_session() -> str:
    """Read the active session name from session.json, defaulting to 'global'."""
    path = _session_file()
    if os.path.isfile(path):
        try:
            with open(path) as f:
                return json.load(f).get("session", "global")
        except (json.JSONDecodeError, OSError):
            pass
    return "global"


def _api(method: str, path: str, body: dict | None = None) -> dict | list:
    """Make an HTTP request to the Honcho API."""
    url = f"{_base_url()}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode() if e.fp else ""
        raise RuntimeError(f"HTTP {e.code}: {err_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Connection error: {e.reason}") from e


def _health_check() -> bool:
    try:
        result = _api("GET", "/health")
        return isinstance(result, dict) and result.get("status") == "ok"
    except RuntimeError:
        return False


def _handle_api_error(err: RuntimeError) -> None:
    msg = str(err)
    print(msg, file=sys.stderr)
    if msg.startswith("Connection error:"):
        print("Is Honcho running? Try: honcho setup", file=sys.stderr)
    sys.exit(1)


def _list_all_sessions() -> list[dict]:
    """Fetch every sessions page instead of silently truncating at one page."""
    items: list[dict] = []
    page = 1
    while True:
        result = _api(
            "POST",
            f"/v3/workspaces/{_workspace()}/sessions/list?size=100&page={page}",
            {},
        )
        batch = result.get("items", []) if isinstance(result, dict) else []
        items.extend(batch)
        pages = result.get("pages", page) if isinstance(result, dict) else page
        if not batch or page >= pages:
            return items
        page += 1


# ── recall ────────────────────────────────────────────────────────────────


def format_conclusions(conclusions: list) -> str:
    """Format conclusions as a markdown list."""
    if not conclusions:
        return "No memories found."
    lines = []
    for c in conclusions:
        content = c.get("content", "")
        cid = c.get("id", "")
        session = c.get("session_id", "")
        created = c.get("created_at", "")[:10]
        meta = f" (id: {cid})" if cid else ""
        session_tag = f" [session: {session}]" if session else ""
        date_tag = f" ({created})" if created else ""
        lines.append(f"- {content}{session_tag}{date_tag}{meta}")
    return "\n".join(lines)


def semantic_search(query: str, session: str, top_k: int = 20) -> list:
    """Query conclusions via semantic search."""
    body: dict = {
        "query": query,
        "top_k": top_k,
        "filters": {
            "observer": _observer(),
            "observed": _observed(),
            "session_id": session,
        },
    }
    result = _api("POST", f"/v3/workspaces/{_workspace()}/conclusions/query", body)
    return result if isinstance(result, list) else []


def list_recent(session: str, size: int = 30) -> list:
    """List recent conclusions (fallback when semantic search returns empty)."""
    body: dict = {
        "filters": {
            "observer_id": _observer(),
            "observed_id": _observed(),
            "session_id": session,
        },
    }
    result = _api("POST", f"/v3/workspaces/{_workspace()}/conclusions/list?size={size}", body)
    if isinstance(result, dict) and "items" in result:
        return result["items"]
    return result if isinstance(result, list) else []


def cmd_recall(args: list[str]) -> None:
    """Retrieve observations via semantic search or recent listing."""
    if not args:
        print("Usage: honcho.py recall <query> | recall --list", file=sys.stderr)
        sys.exit(1)

    session = get_active_session()

    try:
        if args[0] == "--list":
            conclusions = list_recent(session)
            header = f"## Stored Memories (session: {session})\n\n"
        else:
            query = " ".join(args)
            conclusions = semantic_search(query, session)

            if not conclusions:
                conclusions = list_recent(session, size=10)
                if conclusions:
                    header = (
                        f"## Memories (no semantic match for \"{query}\", "
                        f"showing recent — session: {session})\n\n"
                    )
                else:
                    header = ""
            else:
                header = f"## Relevant Memories for: \"{query}\" (session: {session})\n\n"
    except RuntimeError as e:
        _handle_api_error(e)

    print(header + format_conclusions(conclusions))


# ── remember ──────────────────────────────────────────────────────────────


def cmd_remember(args: list[str]) -> None:
    """Read a JSON array of observation strings from stdin and save to Honcho."""
    raw = sys.stdin.read().strip()
    if not raw:
        print("No observations provided on stdin.", file=sys.stderr)
        sys.exit(1)

    try:
        observations = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON on stdin: {e}", file=sys.stderr)
        sys.exit(1)

    if not isinstance(observations, list) or len(observations) == 0:
        print("Expected a non-empty JSON array of observation strings.", file=sys.stderr)
        sys.exit(1)

    conclusions = []
    session = get_active_session()
    for index, obs in enumerate(observations):
        if not isinstance(obs, str) or not obs.strip():
            print(
                f"Observation at index {index} must be a non-empty string.",
                file=sys.stderr,
            )
            sys.exit(1)
        conclusions.append({
            "content": obs.strip(),
            "observer_id": _observer(),
            "observed_id": _observed(),
            "session_id": session,
        })

    # Ensure the session exists (idempotent create)
    with contextlib.suppress(RuntimeError):
        _api("POST", f"/v3/workspaces/{_workspace()}/sessions", {"name": session})

    try:
        result = _api("POST", f"/v3/workspaces/{_workspace()}/conclusions", {
            "conclusions": conclusions,
        })
    except RuntimeError as e:
        _handle_api_error(e)

    count = len(result) if isinstance(result, list) else 0
    print(f"Saved {count} observation(s) to session '{session}'.")


# ── setup ─────────────────────────────────────────────────────────────────


def _read_env_var(env_file: str, key: str) -> str | None:
    """Read a variable from a .env file (simple KEY=VALUE parsing)."""
    try:
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, _, v = line.partition("=")
                    if k.strip() == key:
                        return v.strip().strip('"').strip("'")
    except OSError:
        pass
    return None


def _parse_pg_uri(uri: str) -> dict:
    """Parse a PostgreSQL URI into components."""
    rest = uri
    for prefix in ("postgresql+psycopg://", "postgresql://", "postgres://"):
        if rest.startswith(prefix):
            rest = rest[len(prefix):]
            break

    auth, _, hostpath = rest.rpartition("@")
    user, _, password = auth.partition(":") if auth else ("", "", "")
    hostport, _, dbname = hostpath.partition("/")
    host, _, port_str = hostport.partition(":")
    port = port_str or "5432"

    scheme = "postgresql+psycopg://"
    if user and password:
        base_uri = f"{scheme}{user}:{password}@{host}:{port}/postgres"
    elif user:
        base_uri = f"{scheme}{user}@{host}:{port}/postgres"
    else:
        base_uri = f"{scheme}{host}:{port}/postgres"

    return {
        "user": user,
        "password": password,
        "host": host,
        "port": port,
        "dbname": dbname or "honcho",
        "base_uri": base_uri,
    }


def _provision_database(db_uri: str) -> None:
    """Ensure the target database exists before the Honcho container starts."""
    parsed = _parse_pg_uri(db_uri)
    dbname = parsed["dbname"]
    host = parsed["host"]
    port = parsed["port"]
    user = parsed["user"]
    password = parsed["password"]

    print(f"Checking database '{dbname}' on {host}:{port}...")

    psql_env = dict(os.environ)
    if password:
        psql_env["PGPASSWORD"] = password

    psql_base_args = ["psql", "-h", host, "-p", port]
    if user:
        psql_base_args.extend(["-U", user])

    psql_available = subprocess.run(
        ["which", "psql"], capture_output=True
    ).returncode == 0

    if psql_available:
        check = subprocess.run(
            [*psql_base_args, "-d", "postgres", "-tAc",
             f"SELECT 1 FROM pg_database WHERE datname = '{dbname}'"],
            capture_output=True, text=True, env=psql_env,
        )
        if check.returncode != 0:
            print(f"  Warning: Could not connect to PostgreSQL: {check.stderr.strip()}")
            print(f"  Make sure PostgreSQL is running and accessible at {host}:{port}")
            return

        if "1" not in (check.stdout or ""):
            print(f"  Creating database '{dbname}'...")
            create = subprocess.run(
                [*psql_base_args, "-d", "postgres", "-c",
                 f'CREATE DATABASE "{dbname}"'],
                capture_output=True, text=True, env=psql_env,
            )
            if create.returncode != 0:
                print(f"  Error creating database: {create.stderr.strip()}", file=sys.stderr)
                print(f'  Please create it manually: CREATE DATABASE "{dbname}";')
                return
            print(f"  Database '{dbname}' created.")
        else:
            print(f"  Database '{dbname}' already exists.")

        print("  (pgvector extension + tables will be set up by Honcho on first start)")
        return

    try:
        import psycopg  # type: ignore

        admin_dsn = f"host={host} port={port} dbname=postgres"
        if user:
            admin_dsn += f" user={user}"
        if password:
            admin_dsn += f" password={password}"

        with psycopg.connect(admin_dsn, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
            if not cur.fetchone():
                print(f"  Creating database '{dbname}'...")
                cur.execute(f'CREATE DATABASE "{dbname}"')
                print(f"  Database '{dbname}' created.")
            else:
                print(f"  Database '{dbname}' already exists.")

        print("  (pgvector extension + tables will be set up by Honcho on first start)")
        return
    except ImportError:
        pass
    except Exception as e:
        print(f"  Database check via psycopg failed: {e}", file=sys.stderr)

    print("\n  Could not auto-check database (psql and psycopg not available).")
    print("  Please ensure the database exists before starting Honcho:\n")
    print(f'    CREATE DATABASE "{dbname}";')
    print("\n  Honcho will handle pgvector + schema setup on first start.")


def cmd_setup(args: list[str]) -> None:
    """Bootstrap the Honcho sidecar."""
    honcho_dir = _honcho_dir()
    compose_file = os.path.join(honcho_dir, "docker-compose.yml")

    if not os.path.isfile(compose_file):
        print(f"Error: docker-compose.yml not found at {compose_file}", file=sys.stderr)
        print("Make sure you're in the project root.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(honcho_dir, exist_ok=True)

    env_file = os.path.join(honcho_dir, ".env")
    if not os.path.isfile(env_file):
        example = os.path.join(honcho_dir, ".env.example")
        if os.path.isfile(example):
            shutil.copyfile(example, env_file)
            print(f"Created {env_file} from .env.example.")
        else:
            print(f"Error: neither {env_file} nor {example} exists.", file=sys.stderr)
            sys.exit(1)

    db_uri = _read_env_var(env_file, "HONCHO_DB_URI")
    if db_uri:
        _provision_database(db_uri)
    else:
        print("Using the PostgreSQL service managed by Docker Compose.")

    print("\nStarting Honcho sidecar...")
    result = subprocess.run(
        [
            "docker", "compose", "--project-directory", honcho_dir,
            "-f", compose_file, "up", "-d", "--build",
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"Docker compose failed:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)
    print(result.stdout)

    print("Waiting for Honcho API to be ready...")
    for _attempt in range(300):
        if _health_check():
            print("Honcho API is healthy.")
            break
        time.sleep(2)
    else:
        print("Honcho API did not become healthy within 10 minutes.", file=sys.stderr)
        subprocess.run(
            ["docker", "compose", "--project-directory", honcho_dir, "-f", compose_file, "ps"],
            check=False,
        )
        sys.exit(1)

    workspace = _workspace()
    observer = _observer()
    observed = _observed()

    print(f"Ensuring workspace '{workspace}'...")
    try:
        _api("POST", "/v3/workspaces", {"name": workspace})
    except RuntimeError as e:
        if "409" not in str(e) and "200" not in str(e):
            print(f"Warning: workspace creation: {e}", file=sys.stderr)

    print(f"Ensuring peers '{observer}' and '{observed}'...")
    try:
        _api("POST", f"/v3/workspaces/{workspace}/peers", {"name": observed})
    except RuntimeError as e:
        if "409" not in str(e) and "200" not in str(e):
            print(f"Warning: peer creation ({observed}): {e}", file=sys.stderr)

    try:
        _api("POST", f"/v3/workspaces/{workspace}/peers", {
            "name": observer,
            "configuration": {"observe_me": False},
        })
    except RuntimeError as e:
        if "409" not in str(e) and "200" not in str(e):
            print(f"Warning: peer creation ({observer}): {e}", file=sys.stderr)

    sf = _session_file()
    if not os.path.isfile(sf):
        os.makedirs(os.path.dirname(sf), exist_ok=True)
        with open(sf, "w") as f:
            json.dump({"session": "global"}, f, indent=2)
        print(f"Created session config: {sf} (default: global)")

    print("Ensuring default 'global' session...")
    try:
        _api("POST", f"/v3/workspaces/{workspace}/sessions", {"name": "global"})
    except RuntimeError as e:
        if "409" not in str(e) and "200" not in str(e):
            print(f"Warning: session creation (global): {e}", file=sys.stderr)

    print("\nSetup complete. Memory is ready.")
    print("  - honcho remember                  to save facts")
    print("  - honcho recall                    to query memories")
    print("  - honcho session map <name>        to scope to a project")


# ── status ────────────────────────────────────────────────────────────────


def cmd_status(args: list[str]) -> None:
    """Show Honcho health and memory stats."""
    if _health_check():
        print("Honcho API: HEALTHY")
    else:
        print("Honcho API: NOT REACHABLE")
        print("Run 'honcho setup' to start the sidecar.")
        return

    print(f"Active session: {get_active_session()}")

    try:
        result = _api("POST", f"/v3/workspaces/{_workspace()}/conclusions/list?size=1", {})
        total = result.get("total", 0) if isinstance(result, dict) else "?"
        print(f"Total observations: {total}")
    except RuntimeError:
        print("Total observations: (unable to query)")


# ── session ───────────────────────────────────────────────────────────────


def cmd_session(args: list[str]) -> None:
    """Manage session binding."""
    if not args:
        print("Usage: session map <name> | session list | session show <name>", file=sys.stderr)
        sys.exit(1)

    sub = args[0]

    if sub == "map":
        if len(args) < 2:
            print("Usage: session map <name>", file=sys.stderr)
            sys.exit(1)
        name = args[1]
        sf = _session_file()
        os.makedirs(os.path.dirname(sf), exist_ok=True)
        with open(sf, "w") as f:
            json.dump({"session": name}, f, indent=2)
        print(f"Active session set to: {name}")
        print("Subsequent 'honcho remember' and 'honcho recall' calls will use this session.")

    elif sub == "list":
        try:
            items = _list_all_sessions()
            if not items:
                print("No sessions found.")
                return
            print("Sessions:")
            for s in items:
                name = s.get("name", s.get("id", "?"))
                created = s.get("created_at", "")[:10]
                print(f"  - {name} (created: {created})")
        except RuntimeError as e:
            print(f"Error listing sessions: {e}", file=sys.stderr)

    elif sub == "show":
        if len(args) < 2:
            print("Usage: session show <name>", file=sys.stderr)
            sys.exit(1)
        name = args[1]
        current = get_active_session()
        try:
            session = next(
                (
                    item
                    for item in _list_all_sessions()
                    if item.get("name", item.get("id")) == name
                ),
                None,
            )
        except RuntimeError as e:
            print(f"Error loading session: {e}", file=sys.stderr)
            return
        if session is None:
            print(f"Session not found: {name}", file=sys.stderr)
            return
        details = dict(session)
        details["active"] = current == name
        print(json.dumps(details, indent=2, sort_keys=True))

    else:
        print(f"Unknown session subcommand: {sub}", file=sys.stderr)
        sys.exit(1)


# ── forget ────────────────────────────────────────────────────────────────


def cmd_forget(args: list[str]) -> None:
    """Delete observations."""
    if not args:
        print("Usage: forget <id> | forget --query <q> | forget --session <name>", file=sys.stderr)
        sys.exit(1)

    workspace = _workspace()
    observer = _observer()
    observed = _observed()

    if args[0] == "--query" and len(args) > 1:
        query = " ".join(args[1:])
        results = _api("POST", f"/v3/workspaces/{workspace}/conclusions/query", {
            "query": query,
            "top_k": 10,
            "filters": {"observer": observer, "observed": observed},
        })
        if not results:
            print("No matching observations found.")
            return
        print(f"Found {len(results)} matching observation(s):")
        for c in results:
            print(f"  [{c.get('id', '?')}] {c.get('content', '')[:80]}")
        print("\nTo delete a specific observation: forget <id>")

    elif args[0] == "--session" and len(args) > 1:
        session_name = args[1]
        count = 0
        while True:
            results = _api(
                "POST",
                f"/v3/workspaces/{workspace}/conclusions/list?size=100&page=1",
                {
                    "filters": {
                        "observer_id": observer,
                        "observed_id": observed,
                        "session_id": session_name,
                    },
                },
            )
            items = results.get("items", []) if isinstance(results, dict) else []
            if not items:
                break
            deleted_this_page = 0
            for c in items:
                cid = c.get("id")
                if cid:
                    try:
                        _api("DELETE", f"/v3/workspaces/{workspace}/conclusions/{cid}")
                        count += 1
                        deleted_this_page += 1
                    except RuntimeError as e:
                        print(f"  Failed to delete {cid}: {e}", file=sys.stderr)
            if deleted_this_page == 0:
                break
        if count == 0:
            print(f"No observations found for session '{session_name}'.")
            return
        print(f"Deleted {count} observation(s) from session '{session_name}'.")

    else:
        cid = args[0]
        try:
            _api("DELETE", f"/v3/workspaces/{workspace}/conclusions/{cid}")
            print(f"Deleted observation {cid}.")
        except RuntimeError as e:
            print(f"Error deleting {cid}: {e}", file=sys.stderr)
            sys.exit(1)


# ── config ────────────────────────────────────────────────────────────────


def cmd_config(args: list[str]) -> None:
    """Show or update connection config."""
    if not args or args[0] == "show":
        print(f"Honcho API URL:  {_base_url()}")
        print(f"Workspace:       {_workspace()}")
        print(f"Observer peer:   {_observer()}")
        print(f"Observed peer:   {_observed()}")
        print(f"Honcho dir:      {_honcho_dir()}")
        print(f"Docker Compose:  {os.path.join(_honcho_dir(), 'docker-compose.yml')}")
        print(f"Active session:  {get_active_session()}")
    else:
        print("Config modification is done via the .env file in your Honcho directory (or environment variables).")
        print(f"Edit: {os.path.join(_honcho_dir(), '.env')}")


# ── routing ───────────────────────────────────────────────────────────────


ADMIN_COMMANDS = {
    "setup": cmd_setup,
    "status": cmd_status,
    "session": cmd_session,
    "forget": cmd_forget,
    "config": cmd_config,
}


def cmd_manage(args: list[str]) -> None:
    """Route `manage <subcommand> [args]` to administrative commands."""
    if not args or args[0] in ("-h", "--help"):
        _print_usage()
        return
    sub = args[0]
    handler = ADMIN_COMMANDS.get(sub)
    if not handler:
        print(f"Unknown manage subcommand: {sub}", file=sys.stderr)
        print(f"Available: {', '.join(ADMIN_COMMANDS.keys())}", file=sys.stderr)
        sys.exit(1)
    handler(args[1:])


COMMANDS = {
    "recall": cmd_recall,
    "remember": cmd_remember,
    "manage": cmd_manage,
    **ADMIN_COMMANDS,
}


def _print_usage() -> None:
    print("Honcho Long-Term Memory CLI")
    print()
    print("Commands:")
    print("  recall <query>           Semantic search with recent fallback")
    print("  recall --list            List recent memories in active session")
    print("  remember                 Read JSON string array from stdin and save")
    print("  setup                    Bootstrap Docker Compose sidecar")
    print("  status                   Health check and stats")
    print("  session map <name>       Bind to a Honcho session")
    print("  session list             List all sessions")
    print("  session show <name>      Show session details")
    print("  forget <id>              Delete observation by ID")
    print("  forget --query <q>       Find observations to delete")
    print("  forget --session <name>  Wipe session observations")
    print("  config show              Show connection config")
    print("  manage <subcommand>      Alias for setup|status|session|forget|config")


def main(argv: list[str] | None = None) -> int:
    _load_dotenv()
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        _print_usage()
        return 0

    cmd = args[0]
    handler = COMMANDS.get(cmd)
    if not handler:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        print(f"Available: {', '.join(COMMANDS.keys())}", file=sys.stderr)
        return 1

    handler(args[1:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
