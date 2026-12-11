# Supervised Python computation workers

The first increments of [#17](https://github.com/votecoffee/OpenHMI/issues/17)
provide a source-level process host for trusted named JSON functions and opt-in
HMI action/lifecycle integration. Launcher/workspace configuration, diagnostics UI,
packaged qualification and a parent-authorized write bridge remain open.
Existing `--handlers` modules still use `register(app)` inside the HMI process;
they are not automatically isolated by this change.

## Implemented boundary

`script_host.py` owns one explicitly started spawn process and its private socket.
`script_worker.py` loads a reviewed local file and calls `register_worker(registry)`
in that child. Registered synchronous functions receive `(payload, context)` and
return JSON values. The worker imports no HMI driver, security service or project
store. There is no app/driver proxy, tag RPC or write capability in this protocol.

`script_protocol.py` defines version-one strict messages, ready/action catalog,
request correlation and context snapshots. Context contains project-instance ID,
active revision, user and groups supplied by the caller. It grants no authority;
future runtime integration must populate and validate it server-side. Protocol
validation does not establish that a supplied identity is authenticated.

Messages are UTF-8 JSON with a four-byte length prefix, limited to 256 KiB,
4,096 JSON nodes and depth 16 over the whole message. Catalogs contain at most
100 unique actions. Unknown fields/kinds/versions, duplicate JSON keys,
nonfinite numbers, unsafe integers and Python-only values are rejected. Limits
apply to encoded bytes, including context/envelope overhead.

The host accepts one operation at a time. Additional operations fail immediately
with `WorkerBusy`; there is no pending call queue. One absolute monotonic deadline
covers each request's send and reply, including backpressure and partial frames.
Startup has its own deadline. Optional cancellation is checked while waiting.
Configured startup/call timeouts are positive and at most 300 seconds; base
restart backoff is positive and at most 30 seconds.
The private nonblocking socket is separate from user stdout/stderr.

Successful results must match the in-flight request ID. Handler exceptions and
invalid/oversized results return bounded error codes without exception text and
leave the worker usable. A crash, malformed/unrelated reply, deadline or in-flight
cancellation faults the host and terminates/reaps its owned child. Dispatched
failures are marked uncertain: trusted code may have performed side effects
before failing. Never automatically replay the call, even after a restart.
Cancellation detected before dispatch reports `uncertain=False`.

`ScriptHost.start()` is explicit, including after a fault. The default lifetime budget is
one initial attempt plus two restarts, with exponential backoff from 0.25 seconds
to at most 30 seconds. Both budget and backoff are enforced; reading `status()`
does not restart or perform IPC. Restart re-executes module initialization, so
startup code should avoid side effects. Cached status reports lifecycle phase,
catalog, attempts, current request and the last transport/startup fault; it does
not detect an idle child exit until the next operation.

`close()` is terminal and idempotent. It cancels an active operation, or requests
idle shutdown, then closes the socket and reaps the owned process with bounded
join/terminate/kill attempts. If the OS cannot reap it, ownership is retained and
a replacement cannot start. Deadlines bound wire waits; OS process creation and
termination are not hard real-time guarantees. Close only resources this host
owns; descendant-process containment is not provided.

## Try the source example

After the documented source installation, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m examples.worker_calculations
```

The [example](../examples/worker_calculations.py) calculates a value from supplied
JSON. It creates no HMI project or PLC connection. Put host startup behind
`if __name__ == '__main__':` in standalone programs, as the example does, because
Windows uses spawn rather than fork. Frozen executable launch is not qualified
for this feature yet.

This is failure containment for trusted Python, not an OS security sandbox or a
CPU/memory quota. Code still runs with the user's OS permissions, may import
third-party libraries, and could itself open files or network connections.
Imports/backups never opt a project into execution. No IDE or hot reload is added.

## Source HMI opt-in

Trusted source launch code can pass `worker_handlers=Path(...)` and an optional
`worker_timeout=5.0` to `openhmi.server.create_app`. This is a local Python API,
not a browser/project setting or a new launcher flag. Worker startup happens in
the app lifespan on a background thread. Startup errors or catalog-name conflicts
are logged and reported as unavailable without preventing the rest of the HMI
from starting. Shutdown closes the owned worker before other runtime resources.
Connection-hold mode omits worker loading entirely. Imported projects do not opt
into workers, and existing backup formats/configuration are unchanged.

Registered worker actions appear in the normal designer Action list after startup.
The existing Python-action and button-activation endpoints dispatch them through
the parent activity journal. The parent validates the active binding, supplied
revision, `runtime.operate`, required HMI groups and enable/visibility conditions.
The request's authenticated principal supplies the worker context; the browser
cannot submit its own identity, arbitrary payload or Python source.

A parent-only dispatch guard rechecks the revision/identity and records the
durable dispatch marker plus worker request ID while holding the project apply
lock through the socket send. That lock is released before waiting for Python.
Additional calls are rejected without a dispatch marker or a queue. Journal
failure prevents dispatch and leaves the worker usable.
Project-lock acquisition waits at most 100 ms for normal short critical sections;
continued contention is rejected rather than waiting behind a blocked command or
Apply. If contention occurs at completion, the result is
discarded and the dispatched journal entry remains uncertain.

On completion the parent checks the revision, identity and control conditions
again. Changed/expired identity or a changed project discards the result. Failures
after dispatch remain uncertain in the journal and are never replayed. Success
returns `{"ok": true, "result": ...}` and records `worker_returned`; this proves
the callback returned, not that any machine effect occurred. JSON that resembles
a tag write or command is ordinary data and is never executed. The browser's
standard action button does not render the returned JSON as a display.

When opted in, `GET /api/python-worker` exposes cached lifecycle/catalog/error
state with the existing diagnostics permission (or security-administrator access).
It omits the module path, user callback exception text and result data. The HTTP
status endpoint never starts/restarts a worker. The standard Diagnostics page is
not yet wired to it. Faulted actions retain their catalog entries and fail before
dispatch on subsequent attempts; restart the source runtime for recovery for now.

To try a disposable, in-memory HMI with no PLC connection, from the source repo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn examples.worker_hmi:create_worker_app --factory --host 127.0.0.1 --port 8011
```

Open `http://127.0.0.1:8011`, choose **Describe current operator** on a Python
action button and Apply live. A click is recorded in Activity. The
[example](../examples/worker_hmi.py) is ephemeral; stopping it discards its project.
Do not point tests at an existing project library or infer packaged support from
these source instructions.

## Remaining integration

Keep #17 open for launcher/workspace configuration and external-module backup
semantics, visible diagnostics/recovery controls and frozen-process qualification.
The compatibility policy remains explicit opt-in: `register(app)` is in-process;
`register_worker(registry)` receives only JSON/context in the child. There is no
automatic migration or hot reload. Any future tag/command API must keep writes
in the parent's existing authorization, audit and transaction paths, without an
`Application` proxy or replacement PLC clients. Qualify the packaged boundary
with deterministic local faults before advertising it. Controller, target-station and endurance acceptance
remain separate; no soak or PLC access is part of this increment.

## Design credit

Thanks to Sergio Gallegos / OpenWebHMI for the supervised Python-host design
reference, specifically [host.rs](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/host.rs)
and [worker.rs](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/worker.rs),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`. This implementation is
independently written Python with a private framed-socket protocol; no Rust code
or external protocol implementation was copied. The source HMI action/lifecycle
adapter is also independently implemented against OpenHMI's existing security,
revision and journal contracts. See the
[source-credit policy](contributor-workflow.md#source-credit).
