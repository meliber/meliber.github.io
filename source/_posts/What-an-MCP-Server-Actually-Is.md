---
title: What an MCP Server Actually Is
date: 2026-11-22 10:00:00
tags:
  - MCP
  - AI Agents
  - Linux
categories:
  - AI Tooling
---

When I hear "server" I picture nginx: a daemon listening on 443, ready to answer whoever knocks. So when every agent tool announced "MCP server" support, I assumed the same shape — something I install somewhere, expose a port, safeguard with a certificate.

Then I looked at how my coding agent actually talks to the MCP server it had spawned. There was no port. There was no listener. There was a child process holding three file descriptors.

This is the story of unlearning that word.

<!-- more -->

## The evidence, before the theory

My agent, [Pi](https://pi.dev), had two MCP servers configured. One was called `open-meteo`, a weather service, set up like this:

```json
{
  "mcpServers": {
    "open-meteo": {
      "command": "npx",
      "args": ["-y", "-p", "open-meteo-mcp-server", "open-meteo-mcp-server"]
    }
  }
}
```

I piped raw JSON-RPC at it by hand, pretending to be a client:

```bash
$ { cat handshake.jsonl; sleep 3; } | timeout 45 npx -y -p open-meteo-mcp-server open-meteo-mcp-server
```

```text
initialize  -> {"name":"open-meteo-mcp-server","version":"2.5.6"} protocol 2025-06-18
tools/list  -> 17 tools:
    weather_forecast
    weather_archive
    air_quality
    geocoding
    ...
```

So it does speak a protocol. (This server negotiated the 2025-06-18 revision. The [2026-07-28 revision](https://modelcontextprotocol.io/specification/2026-07-28/changelog) removes the `initialize` handshake and protocol-level sessions, so a newer server may start differently. The wiring below is the same.) But how is it wired? I started it, then looked at the process:

```text
u_str ESTAB  * 60193  users:(("pi",pid=10733,fd=24))
u_str ESTAB  * 60194  users:(("node-MainThread",pid=10794,fd=0))   <- MCP server's stdin
u_str ESTAB  * 60196  users:(("node-MainThread",pid=10794,fd=1))   <- its stdout
u_str ESTAB  * 60198  users:(("node-MainThread",pid=10794,fd=2))   <- its stderr
```

```text
$ ss -ltnp | grep "pid=10794,"
(none)
```

Three anonymous Unix socketpairs between my agent and a child process. No port. Nothing an `nmap` could ever find. The "server" is a subprocess whose standard input and output my agent holds.

The rest of this post is the consequences of that observation.

## "Server" here is a role, not a machine

My intuition came from *network service* vocabulary: an address, many clients, always up. Model Context Protocol borrows the word from **protocol role** vocabulary instead. Inside a conversation, one side provides capabilities and the other consumes them. Whoever provides is the server. Where the bytes travel is a separate, swappable layer.

The spec is explicit about the cast:

- **MCP host** — the application with the loop, the model, the approvals. Your agent.
- **MCP client** — a connector inside the host, one per server, 1:1 with it.
- **MCP server** — the capability provider.
- **Transport** — stdio or streamable HTTP. Orthogonal to all of the above.

The familiar analogy is the language server. `pylsp` has no port, no daemon, no queue of clients: your editor spawns it and they exchange JSON-RPC over pipes. Nobody finds "server" strange there, because it means "the thing on the providing end of this session." The X server *is* the same idea from another angle, and it owns your screen while your program is merely the client.

| | Classic HTTP server | MCP server (stdio) | MCP server (HTTP) |
|---|---|---|---|
| Existence | daemon, stays up | child process, spawned by client | independent endpoint, local or remote |
| Address | `ip:port` | inherited file descriptors | one URL |
| Clients | many, concurrent | exactly one, its parent | possibly many |
| Lifetime | independent | dies with parent | independent |
| Routing | paths and verbs | method name inside the body | one endpoint, no per-tool paths |
| Startup | ops task, deploy | `npx -y ...`, no deploy at all | whoever runs it starts it |

And the HTTP variant is not what I pictured either. My second server, `radius`, is a real `https://` URL — but you cannot `curl` a tool like a page:

```http
POST https://radius.pi.dev/mcp
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search","arguments":{...}}}
```

One endpoint, JSON-RPC in the body, no resource-oriented routes. The tool namespace lives *inside* the payload. It is an RPC endpoint that happens to speak HTTP, not a website.

## What actually happens during a call

Here is the same call from both ends. On the wire, the client writes:

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call",
 "params":{"name":"elevation","arguments":{"latitude":35.02,"longitude":135.75}}}
```

and the server writes back:

```json
{"result":{"content":[{"type":"text","text":"{\"elevation\":[50]}"}]},"jsonrpc":"2.0","id":2}
```

A `CallToolResult`: a bundle of content blocks, optionally `structuredContent` and `isError`. Then the interesting part. From a script running inside my agent's sandbox:

```text
script sees keys: ["content"]
  r.content: [{"type":"text","text":"{\"elevation\":[50]}"}]
  r.isError: undefined
model sees only this: {"elevation":[50]}
```

The server handed back an object. The *script* holds that object. The model sees only what the script chose to return.

The full path, step by step:

1. **Intent.** The model decides to call something. How it expresses that depends on exposure — see below.
2. **Gate.** Every MCP call passes through the host's tool pipeline first: extension handlers, permission prompts. Calls originating inside a script carry a parent call id, so a gate can tell you "this script wants to call `delete_repo`."
3. **Frame.** The client assigns a JSON-RPC `id`, validates `arguments` against the tool's `inputSchema`, and strips its own namespacing (`mcp__open_meteo__elevation` becomes `elevation` on the way out).
4. **Transport.** `write()` to the client's end of the socketpair, which the server reads as fd 0, or `POST` to the URL. Same JSON-RPC message either way; only the framing differs.
5. **Execute.** The server does the work — often by proxying to *another* remote API. A "local" MCP server is frequently a thin adapter, not a source of truth.
6. **Return.** Content blocks come back: text, images, or binary (which the client saves to a temp file and hands the model as a path).
7. **Deliver.** To the transcript, or to the sandbox object.
8. **Continue.** With script-side calls, the turn is not over: the script may make five more calls and do arithmetic before the model sees a single consolidated result.

### The exposure dial

This is the part that changes how an agent behaves day to day. Pi has a tool called `codemode`: instead of calling MCP tools one by one, the model writes a short JavaScript program, and Pi runs it in a sandbox where each MCP tool is a function. That is the default way to reach a server's tools, and one of four exposure settings:

| Exposure | What the model emits | Who sends JSON-RPC | What the model sees |
|---|---|---|---|
| `direct` | a `tool_use` block | the host | full result, truncated |
| `deferred` | a search first, then `tool_use` | the host | full result, truncated |
| `codemode` (default) | JavaScript naming the tool | the script's proxy | only the script's `return` |
| `hidden` | nothing | nobody | nothing |

So my 17-tool weather server contributes *zero* schemas to the model's context. It is not entirely free: Pi connects to every enabled server when a session starts, and gives each one a short entry in the system prompt. But that entry does not grow with the number of tools, so a 50-tool server takes up about as much context at idle as a 2-tool one.

## A real server, as a case study

The abstract spec became concrete for me when I read the documentation for [RustGIS](https://rustgis.app/mcp/), a GIS application that ships itself as an MCP server. It is a good specimen because it exercises everything.

**All three primitives in one process.** Twelve tools (`list_layers`, `view_map`, `snapshot`, `run_command`, `run_tool`, `read_features`, `search_docs`…), every documentation page as a *resource* (`rustgis://docs/cli.md`), and enabled skills as *prompts* via `prompts/list`. That division is instructive: docs are resources because they are inert reference material you attach to a conversation; map operations are tools because they take arguments and have effects.

It also taught me that clients pick primitives à la carte. My agent supports tools and resources but not prompts. RustGIS plans for that: it offers the same skills as resources (`rustgis://skills/<name>`) and through its `search_docs` and `read_doc` tools, so a client that skips prompts can still reach them.

**Three transports, one tool set.** `rustgis-cli mcp --sample` runs a private in-memory project over stdio. `rustgis-cli mcp --attach` runs the same tools but forwards them over a local socket to your *open desktop app*. And while the app's agent support is on, it also serves streamable HTTP on `127.0.0.1:8768/mcp` with a bearer token. Same twelve tools, three different owners of the project, three different trust models.

The `--attach` case is the one I keep thinking about: the process the client spawns is a **shim** — an MCP server that is simultaneously an MCP client to a second endpoint. Role and topology really are independent axes.

**This server also has state.** State is not what makes it a server, but it does make it more than a set of functions. A standalone `rustgis-cli mcp` holds a project in memory. Attach to the desktop app and there is more: an undo history where commands are recorded as `agent 1`, `agent 2`, an active layer scoped per token rather than per connection, and a queue of up to 64 waiting messages. The state belongs to the application, not the protocol: RustGIS describes its own HTTP transport as stateless.

**And it is honest about failure.** These are the errors an attached client can get:

| Code | Meaning |
|---|---|
| `-32001` | queue full, the app is busy |
| `-32002` | waited too long, **cancelled, never runs** |
| `-32003` | reply never arrived, **outcome unknown** — may still complete |
| `-32004` | the app drew no frame for 10 s (modal dialog, minimized) — cancelled |

`-32003` shows why a client should not blindly retry tool calls. Any lost reply leaves the same doubt: the call may already have run. If the outcome is unknown, retrying risks a duplicate export or a duplicated layer. Reads are safe to retry; writes are not. Most server docs leave that hazard implicit; this one names it.

Their security notes have the other useful sentence: *"Any process running as the same user that can read that token uses the same level."* The level is the access granted to connected agents, so the token, not the agent's identity, is what grants it. I had assumed local meant safe. A server bound to `127.0.0.1` with a token, a filesystem, and your project is a genuine trust boundary. "Local" buys latency and setup convenience, not safety.

## Wiring one in, and the decisions behind it

```json
{
  "mcpServers": {
    "rustgis": {
      "command": "/usr/local/bin/rustgis-cli",
      "args": ["mcp", "--sample"],
      "description": "Make maps: open data, run GIS commands, read attribute tables, view the map as PNG.",
      "toolExposure": { "view_map": "direct", "snapshot": "direct" }
    }
  }
}
```

Three decisions, each falling out of the concepts above:

- **Absolute path.** Their docs warn that clients may start the server in a different working directory, so a relative path may not point where I expect.
- **No extra access.** Start with only what the server grants by default, and widen it deliberately: `--folder DIR` for one folder, `--access full` for files and network. (`--yes` is the older way to grant broad access.)
- **Two tools promoted to `direct`.** Image results need the model to *see* a picture; through a script you must forward the block yourself. Declaring just the two PNG tools keeps the rest lazy.

One more thing I learned by accident. While inspecting that wiring I ran `pkill -f open-meteo-mcp-server` — and matched the child process my agent had spawned for the live session, not just my test copies. Nothing broke. The next call reconnected and returned coordinates in 1.8 seconds. Pi treats a dropped connection as something to reopen on the next call, and for a stdio server that means spawning the process again. The weather server had nothing to lose. A `--sample` RustGIS server killed the same way would come back with a fresh project, and any unsaved work would be gone.

## The one-sentence version

An MCP server is a **plugin that advertises capabilities over JSON-RPC**; "server" names its role in that conversation — the providing side — and stdio versus HTTP only decides whether it is a local child process or a remote endpoint.

The model never speaks MCP. It states intent; the host brokers, validates, gates and translates; the server executes and returns a bundle; the host hands that bundle to the caller, and only what the caller passes on becomes context. Once you see the pipes, the port-shaped picture stops coming back.
