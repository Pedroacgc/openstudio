#!/usr/bin/env python3
"""Tokens each way of asking for the 24 sends costs, counted on the program's real text.

Needs tiktoken. Text only: no model runs, so it says nothing about success rate, retries or price.
"""
import json, os, pathlib, re, socket, subprocess, tempfile, time
import tiktoken
ROOT = pathlib.Path(__file__).resolve().parent.parent
count = lambda s: len(tiktoken.get_encoding("o200k_base").encode(s))
tmp = pathlib.Path(tempfile.mkdtemp(prefix="bdaw-tokens-")); env = {**os.environ, "BDAW_HOME": str(tmp / "casa")}
def ctl(*a, stdin=None): return subprocess.run([ROOT / "build/openstudioctl", *a], input=stdin, capture_output=True, text=True, env=env).stdout.strip()
def rpc(method, **params): return json.loads(ctl("mcp", stdin=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n"))["result"]
with socket.socket() as free: free.bind(("127.0.0.1", 0)); port = free.getsockname()[1]
studio = subprocess.Popen([ROOT / "build/openstudio", tmp / "s", "--sim", "--headless", "--seconds", "60", "--port", str(port)], env=env, stdout=subprocess.DEVNULL)
try:
    until = time.time() + 10
    while "revisión" not in ctl("state"):
        if time.time() > until: raise SystemExit("OpenStudio no abrió")
        time.sleep(0.1)
    for i in range(24): ctl("do", "strip_add", f"label=Coro {i}", "kind=track")
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    send = {"selection": "tracks name:coro", "bus": "hall", "db": -18, "tap": "post"}
    def call(name, args): return dump({"name": name, "arguments": args}), rpc("tools/call", name=name, arguments=args)["content"][0]["text"]
    tools = dump(rpc("tools/list")["tools"])
    find, plan = call("search", {"query": "enviar a reverb"}), call("plan", {"operations": [{"name": "send_set", "arguments": send}]})
    kinds = {"targets o selection": ("targets", "array"), "db": ("db", "number"), "pan": ("pan", "number"), "on": ("on", "boolean"), "take": ("take", "integer"), "pos": ("pos", "integer"), "input": ("input", "integer")}
    each = []
    for line in ctl("ops").splitlines():
        name, args, about = re.match(r"(\w+)\((.*)\): (.*)", line).groups(); props = {}
        for a in [x.strip() for x in re.sub(r" \([^)]*\)", "", args).split(",") if x.strip()]:
            k, t = kinds.get(a, (a, "string")); props[k] = {"type": t, **({"items": {"type": "string"}} if t == "array" else {})}
            if k == "targets": props["selection"] = {"type": "string"}
        each.append({"name": name, "description": about, "inputSchema": {"type": "object", "properties": props, "additionalProperties": False}})
    cmd = 'openstudioctl preview send_set selection="tracks name:coro" bus=hall db=-18 tap=post'
    rows = [
        (f"MCP con una herramienta por operación ({len(each)})", count(dump(each)), count(dump({"name": "send_set", "arguments": send})) + count(plan[1])),
        ("MCP de OpenStudio, buscando primero", count(tools), sum(map(count, find + plan))),
        ("MCP de OpenStudio, sin buscar", count(tools), sum(map(count, plan))),
        ("Terminal con su ayuda leída", count(ctl()), count(cmd) + count(ctl("preview", "send_set", "selection=tracks name:coro", "bus=hall", "db=-18", "tap=post"))),
    ]
    print("| Ruta | Inicio | Intercambio | Total |\n|---|---:|---:|---:|")
    for name, a, b in rows: print(f"| {name} | {a:,} | {b:,} | {a + b:,} |")
finally: studio.kill()
