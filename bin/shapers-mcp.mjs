#!/usr/bin/env node
/**
 * Stdio-to-Streamable-HTTP JSON-RPC bridge for the Shapers MCP server.
 */

import { existsSync, readFileSync, realpathSync } from "node:fs";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

export const DEFAULT_MCP_URL = "https://shapers.si/mcp";

function readPackageVersion() {
  try {
    const pkgPath = fileURLToPath(new URL("../package.json", import.meta.url));
    const pkg = JSON.parse(readFileSync(pkgPath, "utf8"));
    return typeof pkg.version === "string" && pkg.version ? pkg.version : "0.1.0";
  } catch {
    return "0.1.0";
  }
}

export const VERSION = readPackageVersion();

export function parseSseEvents(body) {
  const events = [];
  let dataLines = [];

  function flushEvent() {
    if (dataLines.length === 0) return;
    const raw = dataLines.join("\n").trim();
    dataLines = [];
    if (!raw) return;
    const parsed = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      for (const item of parsed) {
        if (item && typeof item === "object" && !Array.isArray(item)) events.push(item);
      }
    } else if (parsed && typeof parsed === "object") {
      events.push(parsed);
    }
  }

  for (const rawLine of body.split(/\r?\n/)) {
    if (rawLine === "") {
      flushEvent();
      continue;
    }
    if (rawLine.startsWith(":")) continue;
    if (rawLine.startsWith("data:")) {
      let val = rawLine.slice(5);
      if (val.startsWith(" ")) val = val.slice(1);
      dataLines.push(val);
    }
  }
  flushEvent();
  return events;
}

export function jsonrpcError(id, code, message) {
  return {
    jsonrpc: "2.0",
    id: id ?? null,
    error: { code, message },
  };
}

export function parseArgs(argv, env = process.env) {
  let url = env.SHAPERS_MCP_URL || DEFAULT_MCP_URL;
  let apiKey = env.SHAPERS_API_KEY || undefined;
  let bearerToken = env.SHAPERS_ACCESS_TOKEN || undefined;
  let timeoutMs = env.SHAPERS_MCP_TIMEOUT_MS
    ? Number(env.SHAPERS_MCP_TIMEOUT_MS)
    : 120000;
  let showHelp = false;
  let showVersion = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") {
      showHelp = true;
    } else if (arg === "--version" || arg === "-v") {
      showVersion = true;
    } else if (arg === "--url" && i + 1 < argv.length) {
      url = argv[++i];
    } else if (arg === "--api-key" && i + 1 < argv.length) {
      apiKey = argv[++i];
    } else if (arg === "--token" && i + 1 < argv.length) {
      bearerToken = argv[++i];
    } else if (arg === "--timeout" && i + 1 < argv.length) {
      timeoutMs = Number(argv[++i]) * 1000;
    } else {
      throw new Error(`Unknown or incomplete option: ${arg}`);
    }
  }

  if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) {
    timeoutMs = 120000;
  }

  return { url, apiKey, bearerToken, timeoutMs, showHelp, showVersion };
}

export class StreamableHTTPBridge {
  constructor({
    url = DEFAULT_MCP_URL,
    apiKey,
    bearerToken,
    timeoutMs = 120000,
    sessionId,
    fetchImpl = fetch,
  } = {}) {
    this.url = url;
    this.apiKey = apiKey || undefined;
    this.bearerToken = bearerToken || undefined;
    this.timeoutMs = timeoutMs;
    this.sessionId = sessionId || undefined;
    this.fetchImpl = fetchImpl;
  }

  buildHeaders() {
    const headers = {
      "Content-Type": "application/json",
      Accept: "application/json, text/event-stream",
      "User-Agent": `shapers-mcp/${VERSION}`,
    };
    if (this.sessionId) headers["Mcp-Session-Id"] = this.sessionId;
    if (this.apiKey) headers["X-API-Key"] = this.apiKey;
    if (this.bearerToken) headers.Authorization = `Bearer ${this.bearerToken}`;
    return headers;
  }

  decodeResponseBody(contentType, body) {
    if (!body || !body.trim()) return [];
    if (contentType.toLowerCase().includes("text/event-stream")) {
      return parseSseEvents(body);
    }
    const parsed = JSON.parse(body);
    if (Array.isArray(parsed)) {
      return parsed.filter((item) => item && typeof item === "object" && !Array.isArray(item));
    }
    if (parsed && typeof parsed === "object") {
      return [parsed];
    }
    return [];
  }

  async sendMessage(payload, stderr = process.stderr) {
    const hasId = Boolean(payload && typeof payload === "object" && !Array.isArray(payload) && "id" in payload);
    const reqId = hasId ? payload.id : null;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);

    try {
      const resp = await this.fetchImpl(this.url, {
        method: "POST",
        redirect: "error", // Never replay credentials or session IDs at another URL.
        headers: this.buildHeaders(),
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      const sid = resp.headers.get("mcp-session-id");
      if (sid) this.sessionId = sid;

      if (resp.status === 202) return [];
      const body = await resp.text();
      if (!resp.ok) {
        if (!hasId) {
          stderr.write(`shapers-mcp: HTTP ${resp.status} on notification: ${body.slice(0, 200)}\n`);
          return [];
        }
        try {
          const parsed = JSON.parse(body);
          if (parsed && typeof parsed === "object" && "jsonrpc" in parsed && "error" in parsed) {
            if (parsed.id == null) parsed.id = reqId;
            return [parsed];
          }
        } catch {
          // fall through to generic JSON-RPC error
        }
        const snippet = (body.trim() || resp.statusText || "HTTP error").slice(0, 300);
        return [jsonrpcError(reqId, -32000, `HTTP ${resp.status}: ${snippet}`)];
      }

      const contentType = resp.headers.get("content-type") || "";
      return this.decodeResponseBody(contentType, body);
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      stderr.write(`shapers-mcp: transport error: ${message}\n`);
      return hasId ? [jsonrpcError(reqId, -32000, `Transport error: ${message}`)] : [];
    } finally {
      clearTimeout(timer);
    }
  }

  async serveStdio(stdin = process.stdin, stdout = process.stdout, stderr = process.stderr) {
    const rl = createInterface({ input: stdin, crlfDelay: Infinity });
    for await (const rawLine of rl) {
      const line = rawLine.trim();
      if (!line) continue;
      let payload;
      try {
        payload = JSON.parse(line);
      } catch (err) {
        stdout.write(`${JSON.stringify(jsonrpcError(null, -32700, `Parse error: ${err.message}`))}\n`);
        continue;
      }
      const responses = await this.sendMessage(payload, stderr);
      for (const resp of responses) {
        stdout.write(`${JSON.stringify(resp)}\n`);
      }
    }
  }
}

function helpText() {
  return [
    `usage: shapers-mcp [--url URL] [--api-key KEY] [--token TOKEN] [--timeout SEC] [--version]`,
    ``,
    `Stdio bridge for the Shapers Streamable HTTP MCP server (${DEFAULT_MCP_URL}).`,
    `Environment variables: SHAPERS_MCP_URL, SHAPERS_API_KEY, SHAPERS_ACCESS_TOKEN, SHAPERS_MCP_TIMEOUT_MS.`,
  ].join("\n");
}

async function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (err) {
    process.stderr.write(`${err.message}\n`);
    process.exitCode = 2;
    return;
  }
  if (opts.showHelp) {
    process.stdout.write(`${helpText()}\n`);
    return;
  }
  if (opts.showVersion) {
    process.stdout.write(`shapers-mcp ${VERSION}\n`);
    return;
  }
  const bridge = new StreamableHTTPBridge({
    url: opts.url,
    apiKey: opts.apiKey,
    bearerToken: opts.bearerToken,
    timeoutMs: opts.timeoutMs,
  });
  await bridge.serveStdio();
}

const isEntrypoint = process.argv[1] && existsSync(process.argv[1]) &&
  fileURLToPath(import.meta.url) === realpathSync(process.argv[1]);
if (isEntrypoint) {
  main().catch((err) => {
    process.stderr.write(`shapers-mcp fatal: ${err?.stack || err}\n`);
    process.exitCode = 1;
  });
}
