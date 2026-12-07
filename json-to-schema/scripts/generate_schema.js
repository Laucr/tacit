#!/usr/bin/env node
/**
 * generate_schema.js — Infer a draft-07 JSON Schema from a sample JSON file.
 *
 * Mechanically implements:
 * - JSON type inference (integer vs number, boolean, string, null, array, object)
 * - Factoring repeated sub-objects (>=3 fields, identical key sets & shapes) into #/definitions/*
 * - Semantic annotations for ISO/datetime strings, HTML snippets, and signed URLs
 * - No `required` inferred from a single sample
 *
 * Usage: node generate_schema.js <sample.json> [--out <schema.json>]
 */
"use strict";

const fs = require("fs");
const path = require("path");

const ISO_DT_RE = /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?$/;
const HTML_RE = /<(p|div|br|span|ul|ol|li|a|img|h[1-6])\b/i;

function toPascal(name) {
  return name
    .replace(/\.json$/i, "")
    .split(/[^a-zA-Z0-9]+/)
    .filter(Boolean)
    .map((p) => p[0].toUpperCase() + p.slice(1))
    .join("") || "Document";
}

function inferNode(val) {
  if (val === null) return { type: "null" };
  if (Array.isArray(val)) {
    if (val.length === 0) return { type: "array", items: {} };
    const itemSchemas = val.map(inferNode);
    const sigs = new Set(itemSchemas.map((s) => JSON.stringify(s)));
    if (sigs.size === 1) return { type: "array", items: itemSchemas[0] };
    return { type: "array", items: { anyOf: [...sigs].map((s) => JSON.parse(s)) } };
  }
  if (typeof val === "object") {
    const props = {};
    for (const k of Object.keys(val)) {
      props[k] = inferNode(val[k]);
    }
    return { type: "object", properties: props };
  }
  if (typeof val === "boolean") return { type: "boolean" };
  if (typeof val === "number") return { type: Number.isInteger(val) ? "integer" : "number" };
  if (typeof val === "string") {
    const node = { type: "string" };
    if (ISO_DT_RE.test(val)) {
      node.format = "date-time";
    } else if (/^https?:\/\//i.test(val) && /q-sign-algorithm=|X-Amz-Signature=|Signature=/i.test(val)) {
      node.format = "uri";
      node.description = "Pre-signed URL";
    } else if (HTML_RE.test(val)) {
      node.description = "HTML string";
    }
    return node;
  }
  return {};
}

function canonicalSig(node) {
  if (!node || node.type !== "object" || !node.properties) return null;
  const keys = Object.keys(node.properties).sort();
  if (keys.length < 3) return null;
  const ordered = {};
  for (const k of keys) ordered[k] = node.properties[k];
  return JSON.stringify(ordered);
}

function factorDefinitions(rootSchema) {
  const counts = new Map();
  const sampleName = new Map();

  function walk(node, keyHint, isRoot) {
    if (!node || typeof node !== "object") return;
    if (!isRoot) {
      const sig = canonicalSig(node);
      if (sig) {
        counts.set(sig, (counts.get(sig) || 0) + 1);
        if (!sampleName.has(sig)) sampleName.set(sig, toPascal(keyHint || "SharedObject"));
      }
    }
    if (node.properties) {
      for (const [k, v] of Object.entries(node.properties)) walk(v, k, false);
    }
    if (node.items) walk(node.items, keyHint ? keyHint.replace(/s$/, "") : "Item", false);
    if (Array.isArray(node.anyOf)) node.anyOf.forEach((v) => walk(v, keyHint, false));
  }
  walk(rootSchema, "Root", true);

  const definitions = {};
  const sigToDef = new Map();
  let idx = 1;
  for (const [sig, count] of counts.entries()) {
    if (count < 2) continue;
    let name = sampleName.get(sig) || `Shared${idx++}`;
    while (definitions[name]) name = `${name}${idx++}`;
    definitions[name] = { type: "object", properties: JSON.parse(sig) };
    sigToDef.set(sig, name);
  }

  function replace(node, isRoot) {
    if (!node || typeof node !== "object") return node;
    if (!isRoot) {
      const sig = canonicalSig(node);
      if (sig && sigToDef.has(sig)) return { $ref: `#/definitions/${sigToDef.get(sig)}` };
    }
    if (node.properties) {
      for (const k of Object.keys(node.properties)) {
        node.properties[k] = replace(node.properties[k], false);
      }
    }
    if (node.items) node.items = replace(node.items, false);
    if (Array.isArray(node.anyOf)) node.anyOf = node.anyOf.map((v) => replace(v, false));
    return node;
  }

  replace(rootSchema, true);
  if (Object.keys(definitions).length > 0) rootSchema.definitions = definitions;
  return rootSchema;
}

function generateSchema(sample, title) {
  const inferred = inferNode(sample);
  const schema = {
    $schema: "http://json-schema.org/draft-07/schema#",
    title: toPascal(title),
    ...inferred,
  };
  return factorDefinitions(schema);
}

if (require.main === module) {
  const args = process.argv.slice(2);
  if (args.length < 1 || args.includes("-h") || args.includes("--help")) {
    process.stderr.write("Usage: node generate_schema.js <sample.json> [--out <schema.json>]\n");
    process.exit(args.length < 1 ? 2 : 0);
  }
  const samplePath = args[0];
  const outIdx = args.indexOf("--out");
  const outPath = outIdx >= 0 ? args[outIdx + 1] : null;

  const sample = JSON.parse(fs.readFileSync(samplePath, "utf8"));
  const schema = generateSchema(sample, path.basename(samplePath));
  const json = JSON.stringify(schema, null, 2) + "\n";
  if (outPath) {
    fs.writeFileSync(outPath, json, "utf8");
  } else {
    process.stdout.write(json);
  }
}

module.exports = { generateSchema };
