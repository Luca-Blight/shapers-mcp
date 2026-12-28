import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, symlinkSync } from "node:fs";
import http from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { PassThrough } from "node:stream";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  DEFAULT_MCP_URL,
  StreamableHTTPBridge,
  VERSION,
  parseArgs,
  parseSseEvents,
} from "../bin/shapers-mcp.mjs";

const CLI_PATH = fileURLToPath(new URL("../bin/shapers-mcp.mjs", import.meta.url));

function startMockServer() {
  const recorder = { mode: "json", requests: [] };
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const body = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      recorder.requests.push({ headers: req.headers, body });

      if (recorder.mode === "redirect" && req.url === "/mcp") {
        res.writeHead(307, { Location: "/other" });
        res.end();
        return;
      }

      if (recorder.mode === "error_401") {
        res.writeHead(401, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            jsonrpc: "2.0",
            id: body.id,
            error: { code: -32001, message: "Unauthorized" },
          }),
        );
        return;
      }

      if (recorder.mode === "error_500") {
        res.writeHead(500, { "Content-Type": "text/plain" });
        res.end("upstream failure");
        return;
      }

      if (body.method === "notifications/initialized") {
        res.writeHead(202);
        res.end();
        return;
      }

      if (body.method === "initialize") {
        res.writeHead(200, {
          "Content-Type": "application/json",
          "Mcp-Session-Id": "sess-node-123",
        });
        res.end(
          JSON.stringify({
            jsonrpc: "2.0",
            id: body.id,
            result: {
              protocolVersion: "2025-06-18",
              serverInfo: { name: "si.shapers/shapers", version: "0.2.6" },
            },
          }),
        );
        return;
      }

      if (recorder.mode === "sse") {
        res.writeHead(200, { "Content-Type": "text/event-stream" });
        res.end(
          [
            "event: message",
            `data: {"jsonrpc":"2.0","method":"notifications/progress","params":{"progress":1}}`,
            "",
            "event: message",
            `data: {"jsonrpc":"2.0","id":${JSON.stringify(body.id)},"result":{"tools":[{"name":"find_candidates"}]}}`,
            "",
          ].join("\n"),
        );
        return;
      }

      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          jsonrpc: "2.0",
          id: body.id,
          result: { tools: [{ name: "find_candidates" }] },
        }),
      );
    });
  });

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, recorder, url: `http://127.0.0.1:${addr.port}/mcp` });
    });
  });
}

test("bridges initialize, session ID, 202 notification, and auth headers", async () => {
  const { server, recorder, url } = await startMockServer();
  try {
    const stdin = new PassThrough();
    const stdoutChunks = [];
    const stderrChunks = [];
    const stdout = new PassThrough();
    const stderr = new PassThrough();
    stdout.on("data", (c) => stdoutChunks.push(c.toString("utf8")));
    stderr.on("data", (c) => stderrChunks.push(c.toString("utf8")));

    const bridge = new StreamableHTTPBridge({
      url,
      apiKey: "sh_test_key",
      bearerToken: "tok_xyz",
    });

    stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} })}\n`);
    stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`);
    stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list" })}\n`);
    stdin.end();

    await bridge.serveStdio(stdin, stdout, stderr);

    const lines = stdoutChunks
      .join("")
      .split(/\r?\n/)
      .filter((l) => l.trim())
      .map((l) => JSON.parse(l));
    assert.equal(lines.length, 2);
    assert.equal(lines[0].id, 1);
    assert.equal(lines[0].result.serverInfo.name, "si.shapers/shapers");
    assert.equal(lines[1].id, 2);
    assert.equal(lines[1].result.tools[0].name, "find_candidates");

    assert.equal(recorder.requests.length, 3);
    assert.equal(recorder.requests[0].headers["x-api-key"], "sh_test_key");
    assert.equal(recorder.requests[0].headers.authorization, "Bearer tok_xyz");
    assert.equal(recorder.requests[0].headers["mcp-session-id"], undefined);
    assert.equal(recorder.requests[1].headers["mcp-session-id"], "sess-node-123");
    assert.equal(recorder.requests[2].headers["mcp-session-id"], "sess-node-123");
  } finally {
    server.close();
  }
});

test("handles SSE responses and HTTP error envelopes", async () => {
  const { server, recorder, url } = await startMockServer();
  try {
    const bridge = new StreamableHTTPBridge({ url });

    recorder.mode = "sse";
    const sseResp = await bridge.sendMessage({ jsonrpc: "2.0", id: 7, method: "tools/list" });
    assert.equal(sseResp.length, 2);
    assert.equal(sseResp[0].method, "notifications/progress");
    assert.equal(sseResp[1].id, 7);
    assert.equal(sseResp[1].result.tools[0].name, "find_candidates");

    recorder.mode = "error_401";
    const err401 = await bridge.sendMessage({ jsonrpc: "2.0", id: 8, method: "tools/list" });
    assert.equal(err401[0].id, 8);
    assert.equal(err401[0].error.code, -32001);

    recorder.mode = "error_500";
    const err500 = await bridge.sendMessage({ jsonrpc: "2.0", id: 9, method: "tools/list" });
    assert.equal(err500[0].id, 9);
    assert.equal(err500[0].error.code, -32000);
    assert.match(err500[0].error.message, /HTTP 500/);
  } finally {
    server.close();
  }
});

test("parses multi-line SSE payloads, CLI flags, --help, and --version", () => {
  const events = parseSseEvents('event: message\ndata: {"jsonrpc":"2.0",\ndata: "id":3,"result":{}}\n\n');
  assert.deepEqual(events, [{ jsonrpc: "2.0", id: 3, result: {} }]);

  const parsed = parseArgs(["--url", "https://example.test/mcp", "--timeout", "10"], {
    SHAPERS_API_KEY: "env_key",
  });
  assert.equal(parsed.url, "https://example.test/mcp");
  assert.equal(parsed.apiKey, "env_key");
  assert.equal(parsed.timeoutMs, 10000);
  assert.equal(DEFAULT_MCP_URL, "https://shapers.si/mcp");
  assert.equal(new StreamableHTTPBridge().url, DEFAULT_MCP_URL);
  assert.equal(parseArgs([], {}).url, DEFAULT_MCP_URL);
  assert.equal(parseArgs([], { SHAPERS_MCP_URL: "" }).url, DEFAULT_MCP_URL);
  const env = { SHAPERS_MCP_URL: "https://mcp.shapers.si/mcp" };
  assert.equal(parseArgs([], env).url, env.SHAPERS_MCP_URL);
  assert.equal(parseArgs(["--url", parsed.url], env).url, parsed.url);

  const ver = spawnSync(process.execPath, [CLI_PATH, "--version"], { encoding: "utf8" });
  assert.equal(ver.status, 0);
  assert.match(ver.stdout, new RegExp(`shapers-mcp ${VERSION}`));

  const help = spawnSync(process.execPath, [CLI_PATH, "--help"], { encoding: "utf8" });
  assert.equal(help.status, 0);
  assert.match(help.stdout, /SHAPERS_API_KEY/);
});

test("npm-style symlink runs the CLI and reports the canonical endpoint", () => {
  const dir = mkdtempSync(join(tmpdir(), "shapers-"));
  try {
    const command = join(dir, "shapers-mcp");
    symlinkSync(CLI_PATH, command);
    const result = spawnSync(process.execPath, [command, "--help"], { encoding: "utf8" });
    assert.equal(result.status, 0);
    assert.ok(result.stdout.includes(DEFAULT_MCP_URL));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("never replay credentials or a session on redirect", async () => {
  const { server, recorder, url } = await startMockServer();
  try {
    recorder.mode = "redirect";
    const bridge = new StreamableHTTPBridge({ url, apiKey: "test", sessionId: "private" });
    const reply = await bridge.sendMessage({ jsonrpc: "2.0", id: 1, method: "tools/list" }, new PassThrough());
    assert.equal(recorder.requests.length, 1);
    assert.equal(reply[0].error.code, -32000);
  } finally {
    server.close();
  }
});
