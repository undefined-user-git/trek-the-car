import requests
import json

MCP_URL = "http://localhost:8080/mcp"

BASE_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json"
}

session_id = None

def parse_sse(resp):
    """Parse Server-Sent Events (SSE) into JSON messages"""
    results = []
    for line in resp.iter_lines(decode_unicode=True):
        if not line or line.startswith("event:"):
            continue
        if line.startswith("data:"):
            data_str = line[len("data: "):]
            try:
                results.append(json.loads(data_str))
            except json.JSONDecodeError:
                print("⚠️ Skipping non-JSON:", data_str)
    return results


def rpc_call(method, params=None, request_id=None, notify=False):
    """Send a JSON-RPC call to MCP server"""
    global session_id

    payload = {
        "jsonrpc": "2.0",
        "method": method
    }
    if not notify:
        if request_id is None:
            raise ValueError("Request id required for non-notifications")
        payload["id"] = request_id
    payload["params"] = params or {}

    headers = BASE_HEADERS.copy()
    if session_id:
        headers["Mcp-Session-Id"] = session_id

    resp = requests.post(MCP_URL, headers=headers, data=json.dumps(payload), stream=True)

    # capture session id if server returns one
    if "Mcp-Session-Id" in resp.headers:
        session_id = resp.headers["Mcp-Session-Id"]

    resp.raise_for_status()
    return parse_sse(resp)


if __name__ == "__main__":
    # 1. Initialize
    init_params = {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "python-client", "version": "0.1"}
    }
    init_resp = rpc_call("initialize", init_params, request_id=1)
    print("Initialize response:", json.dumps(init_resp, indent=2))
    print("Got session id:", session_id)

    # 2. Send notifications/initialized
    rpc_call("notifications/initialized", {}, notify=True)
    print("Sent notifications/initialized")

    # 3. List tools
    tools = rpc_call("tools/list", {}, request_id=2)
    print("Tools list:", json.dumps(tools, indent=2))

    # 4. Example: call list-databases
    dbs = rpc_call("tools/call", {
        "name": "list-databases",
        "arguments": {}
    }, request_id=3)
    print("Databases:", json.dumps(dbs, indent=2))
