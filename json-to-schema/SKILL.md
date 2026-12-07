---
name: json-to-schema
description: Convert a sample .json file into a draft-07 JSON Schema with shared sub-structures factored into $ref definitions and semantic annotations. Use when asked to derive a JSON Schema or document a payload shape.
---

# JSON → Draft-07 JSON Schema

## Workflow
1. **Generate draft schema mechanically:**
   `node json-to-schema/scripts/generate_schema.js <sample.json> --out <basename>_schema.json`
   (Infers draft-07 types, factors repeated ≥3-key sub-objects into `#/definitions/*`, tags ISO datetimes / HTML / pre-signed URLs, and omits `required` on single-sample input.)
2. **Apply semantic judgment:**
   - Rename auto-generated `definitions` keys to meaningful domain names (e.g. `UserSummary`, `Address`, not `Shared1`).
   - Convert small enumerated-key maps (e.g. `{"A": ..., "B": ..., "C": ...}`) to `additionalProperties` instead of fixed `properties`.
   - Add concise `description` notes only for non-obvious domain fields; skip generic fields (`id`, `name`, `count`).
   - Flag empty arrays/objects as ambiguous in your handoff rather than guessing item types; only add `required` if the user explicitly asked or supplied multiple samples.
3. **Validate before saving:**
   `node json-to-schema/scripts/validate_schema.js <basename>_schema.json <sample.json>`
