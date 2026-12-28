"""Unauthenticated release preflight. Never sign a payment or follow a redirect."""

import base64
from decimal import Decimal
import json
import re
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request

ORIGIN = "https://shapers.si"
MCP = ORIGIN + "/mcp"
METADATA = "/.well-known/oauth-protected-resource"
NETWORK = "eip155:8453"
ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
PAYEE = "0xE3D9241cac33977c00A7D4B56b77764834A484f4"
AMOUNTS = {
    "/tools/find_candidates": "350000",
    "/tools/find_similar_projects": "100000",
    "/tools/get_profile": "100000",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def request(path, expected=200, payload=None):
    headers = {"User-Agent": "shapers-mcp-preflight/1.0", "Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers.update({"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    req = Request(ORIGIN + path, data=data, headers=headers)
    try:
        response = build_opener(NoRedirect).open(req, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        print(req.get_method(), path, response.status, flush=True)
        require(response.status == expected, f"{path} expected direct HTTP {expected}")
        return response.headers, json.load(response)


def check_offer(obj, path):
    offer, = obj["accepts"]
    expected = {"scheme": "exact", "network": NETWORK, "asset": ASSET,
                "payTo": PAYEE, "amount": AMOUNTS[path]}
    for key, value in expected.items():
        require(offer[key] == value, f"{path} wrong {key}")


def check_resources(doc):
    require(doc["enabled"] is True, "x402 disabled")
    resources = doc["resources"]
    require(sorted(r["path"] for r in resources) == sorted(AMOUNTS), "missing, extra or duplicate resources")
    for item in resources:
        path = item["path"]
        require(item["method"] == "POST" and item["resource"] == ORIGIN + path, f"{path} wrong method or URL")
        check_offer(item, path)


def check_challenge(doc, path):
    require(doc["x402Version"] == 2 and doc["resource"]["url"] == ORIGIN + path, f"{path} bad challenge")
    check_offer(doc, path)


def check_origin():
    _, spec = request("/openapi.json")
    require([s["url"] for s in spec["servers"]] == [ORIGIN], "wrong OpenAPI server")
    check_resources(spec["x-x402"])
    for path, amount in AMOUNTS.items():
        route = spec["paths"][path]
        post = route["post"]
        require("servers" not in route and "servers" not in post, f"{path} server override")
        info = post["x-payment-info"]
        require(info["network"] == NETWORK and info["asset"] == ASSET and info["payTo"] == PAYEE
                and Decimal(info["price"]["amount"]) * 10**6 == int(amount), f"{path} wrong OpenAPI terms")

    _, discovery = request("/.well-known/x402")
    require(discovery["openapi"] == ORIGIN + "/openapi.json" and discovery["x402Version"] == 2,
            "wrong discovery link or version")
    check_resources(discovery)
    for path in ("/.well-known/mcp.json", "/.well-known/agent-card.json"):
        _, card = request(path)
        require(card["url"] == MCP, f"{path} wrong MCP URL")

    headers, _ = request("/mcp", 401, {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "shapers-preflight", "version": "1"}},
    })
    challenge = headers["WWW-Authenticate"]
    match = re.search(r'\bresource_metadata="([^"]+)"', challenge)
    require(challenge.lower().startswith("bearer ") and match and match[1] == ORIGIN + METADATA,
            "wrong OAuth challenge")
    _, metadata = request(METADATA)
    require(metadata["resource"] == MCP and metadata["authorization_servers"]
            and all(s.startswith("https://") for s in metadata["authorization_servers"]), "wrong OAuth metadata")

    for path in ("/tools/listing", "/mcp/x402/listing"):
        _, listing = request(path)
        require(listing["enabled"] and listing["mcp_url"] == MCP and listing["network"] == NETWORK,
                f"{path} wrong listing")
        for route, amount in AMOUNTS.items():
            name = route.split("/")[-1]
            tool = listing["tools"][name]
            require(tool["mcp_url"] == MCP and Decimal(tool["price_usd"]) == Decimal(listing["pricing"][name])
                    == Decimal(amount) / 10**6, f"{path} wrong listing for {name}")
    _, coverage = request("/tools/coverage")
    require(coverage["groups"], "empty coverage")
    for path in AMOUNTS:
        headers, body = request(path, 402, {})
        check_challenge(json.loads(base64.b64decode(headers["PAYMENT-REQUIRED"], validate=True)), path)
        check_challenge(body, path)


if __name__ == "__main__":
    try:
        check_origin()
    except Exception as exc:
        sys.exit(f"BLOCK release: {exc}")
    print("Public checks passed. Fresh OAuth and release approval are separate gates.")
