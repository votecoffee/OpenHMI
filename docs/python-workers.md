# Supervised Python computation workers

The first increment of [#17](https://github.com/votecoffee/OpenHMI/issues/17)
provides a source-level process host for trusted named JSON functions. It is not
yet connected to designer actions, the launcher, HTTP diagnostics or PLC writes.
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

`start()` is explicit, including after a fault. The default lifetime budget is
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

## Remaining integration

Keep #17 open until the HMI opt-in configuration, lifecycle/diagnostics and
legacy-handler compatibility policy are delivered. A parent-side action bridge
must retain authenticated user/group, active project/revision, audit and existing
transaction/write authority. It must fence stale replies and uncertain effects;
do not pass the current `Application` object or create worker PLC clients.
Qualify source and frozen startup/shutdown with deterministic local faults before
enabling that integration. Controller, target-station and endurance acceptance
remain separate; no soak or PLC access is part of this increment.

## Design credit

Thanks to Sergio Gallegos / OpenWebHMI for the supervised Python-host design
reference, specifically [host.rs](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/host.rs)
and [worker.rs](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/worker.rs),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`. This implementation is
independently written Python with a private framed-socket protocol; no Rust code
or external protocol implementation was copied. See the
[source-credit policy](contributor-workflow.md#source-credit).
