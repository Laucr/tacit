---
name: fleet-secrets
description: >-
  Use when any fleet bot needs a secret (Slack bot token, XFlux, Cloudflare,
  Mem0), after a box wipe, or when the user says a secret rotated — local box
  store and env only; Infisical is retired.
---
# Fleet secrets

Canonical loader: `/home/box/agent-data/fleet-secrets/load.py`  
Config: `/home/box/agent-data/fleet-secrets/config.json`  
Also see `/home/box/agent-data/fleet-secrets/README.md`.

## Policy
1. **Local only** — env, then `box-secrets.json` (`card.*` preferred, `secrets.*` also checked; Mem0 reads `secrets.*`).
2. **Infisical is retired** — do not fetch, write-through, or `--refresh` from Infisical.
3. **On miss or rotation** — restore with a masked secret-request (never paste in chat), then write into `card.*` and `secrets.*`, merging with any keys still in env so a platform write does not drop earlier secrets.
4. **Never print secret values.** Presence checks print names + ok/source only.

## Happy path (code)
```python
import importlib.util
spec = importlib.util.spec_from_file_location("fs", "/home/box/agent-data/fleet-secrets/load.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
tok = mod.get_secret("SLACK_BOT_TOKEN", required=True)
```

## CLI
```bash
# presence / which layer (no values)
python3 /home/box/agent-data/fleet-secrets/load.py --source SLACK_BOT_TOKEN XFLUX_API_KEY MEM0_API_KEY CLOUDFLARE_API_KEY
```

`--refresh` is deprecated and only re-checks the local store.

## After a box wipe or an unreadable store
1. Restore each needed key with a masked secret-request — never paste in chat.
2. Write them into `card.*` and `secrets.*`, merging with any keys still in env.
3. If `box-secrets.json` is owned by `sand-host` and unreadable to `box`, `sudo chown box:box` and `chmod 600` it.
4. Run a presence check (names only).

Expected keys: `SLACK_BOT_TOKEN`, `XFLUX_API_KEY`, `MEM0_API_KEY`, `CLOUDFLARE_API_KEY`.

## Anti-jobs
- Do not call Infisical or restore `INFISICAL_CLIENT_SECRET` as a required bootstrap.
- Do not ask the user to paste tokens into chat; use secret-request / existing store.
- Do not dump `box-secrets.json` contents into transcripts.
