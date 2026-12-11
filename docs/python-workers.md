# Supervised Python computation workers

The first increments of [#17](https://github.com/votecoffee/OpenHMI/issues/17)
provide a source-level process host for trusted named JSON functions and opt-in
HMI action/lifecycle integration, source-launcher configuration and versioned
project-library backups, protected Diagnostics recovery and declared read-only tag
snapshots and explicit command proposals. Windows ZIP/standalone and managed
watchdog qualification now pass together on the recorded extended candidate.
Existing `--handlers` modules still use `register(app)` inside the HMI process;
they are not automatically isolated by this change.

## Implemented boundary

`script_host.py` owns one explicitly started spawn process and its private socket.
`script_worker.py` loads a reviewed local file and calls `register_worker(registry)`
in that child. Registered synchronous functions receive `(payload, context)` and
return JSON values or an explicit command proposal. The worker endpoint neither constructs nor receives an HMI
driver, security service or project store. Spawn may import the launch module;
that does not transfer its live service instances. There is no app/driver proxy,
interactive tag RPC or raw tag-write capability in this protocol. Declared cached
tag inputs are copied into the invocation payload by the parent runtime; command
proposals return to the parent for authorization and durable submission.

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

Worker recovery is explicit, including after a fault. The default lifetime budget is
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
Windows uses spawn rather than fork. See the build-specific Windows qualification
records below for the frozen computation and extended snapshot/command boundaries.

This is failure containment for trusted Python, not an OS security sandbox or a
CPU/memory quota. Code still runs with the user's OS permissions, may import
third-party libraries, and could itself open files or network connections.
Imports/backups never opt a project into execution. No IDE or hot reload is added.

## Declared read-only tag inputs

An action can declare up to 32 distinct logical tag aliases when registering:

```python
def describe_tank(payload, context):
    sample = payload['tag_snapshot']['samples']['TankLevel']
    return {'level': sample['value'] if sample['quality'] == 'good' else None,
            'quality': sample['quality']}

def register_worker(registry):
    registry.register_action('describe_tank', 'Describe tank', describe_tank,
                             read_tags=['TankLevel'])
```

The runnable [HMI example](../examples/worker_hmi.py) includes this action. Select
it on an applied Python-action button. The parent checks the binding, permissions,
groups and enabled state before capturing an independent request-time copy. It
uses the existing runtime cache and freshness rules; it adds no PLC reads,
subscriptions, retries or clients. A PLC tag without existing acquisition demand
may therefore be pending or stale. Declare logical aliases, including configured
UDT members such as `Machine.Running`, rather than physical PLC addresses. A
declared structure root includes its complete cached JSON value.

`payload['tag_snapshot']` contains `captured_at` and a `samples` map of only the
declared aliases. Each sample has `value`, `quality` and `timestamp`, plus available
`age_seconds`, `quality_reason` and bounded `error`. Good values preserve exact
JSON types, including zero, false, strings and structures. Bad, pending and stale
samples retain quality metadata but have a null value. An unknown alias is bad
with `quality_reason='unknown'`; it does not hide healthy declared inputs. Tag
values are not copied into the action journal; dispatch records alias names and
capture time. A callback may return values to its
authorized caller, so review what it returns.

Tags can have different acquisition timestamps; this is not an atomic PLC scan.
Snapshots describe the capture time, not the value at callback completion. Tag
changes alone do not cancel computation. Project/revision/operator changes still
discard the result through existing completion checks. Snapshots are not PLC
interlocks or write authorization. Input structure/frame limits apply before
dispatch; rejected oversized input leaves the worker ready. The browser cannot
select extra tag inputs. Existing callbacks without `read_tags` retain their
original payload. Recovery pins read declarations as part of the action catalog;
changing declarations requires reviewed runtime relaunch.

Source HTTP/SQL/spawn tests cover cached local scalar/UDT inputs, injected quality
faults, permission denial, oversized input, concurrent Apply and changed-catalog
recovery. Actual browser validators accept valid descriptors and reject malformed
declarations. Those tests alone do not establish native or controller acceptance;
frozen results are recorded separately below.

## Explicit command proposals

Trusted actions can declare up to 16 distinct applied command IDs and return one
typed proposal after computation completes:

```python
from openhmi.script_worker import propose_command

def request_cycle(payload, context):
    return propose_command('cycle', {'decision': 'requested'})

def register_worker(registry):
    registry.register_action('request_cycle', 'Request cycle', request_cycle,
                             commands=['cycle'])
```

This requires an existing applied `cycle` command and writable command UDT,
configured through the normal HMI command workflow. Bind an applied Python-action
button to `request_cycle`. The proposal names a logical command, never an address,
sequence number or writable tag value. Ordinary returned dictionaries, including
ones with `command`, `write` or `kind` keys, remain data and cannot submit anything.
A callback can also return ordinary JSON without proposing a command.

The child encodes proposals as a distinct correlated protocol reply. Both worker
and host check the action's declared command IDs; recovery pins declarations as
part of the action catalog. After receiving a proposal, the parent rechecks the
original button binding, active revision, operator/provider/groups and enabled
state while holding the project/Apply guard. It then requires the command's own
security groups and uses the existing `CommandService.submit` path. That service
retains freshness, PLC permit, physical channel ownership, outstanding-transaction
exclusion, durable sequence allocation, journal-before-send and write/readback
ownership. Recipe commit channels still require the recipe-transfer workflow.

Successful HTTP replies include the normal `transaction` receipt and optional
computation `result`. The request sequence was submitted; this does not mean the
equipment completed. Buttons display request-dispatched feedback and validate
command receipts even in Python mode. Use command history for subsequent PLC
acceptance/completion. The Python action, worker request and command transaction
share one operation ID in Activity; command dispatch updates that same journal
before the physical send. Sample/computation values are not journaled.

A callback crash/deadline or discarded stale result never submits a command.
If a command is refused after the callback ran, Activity may remain uncertain
because trusted Python itself could have had side effects; no command transaction
is created for a permission/permit refusal. A journal failure at command dispatch
interrupts the reserved transaction without writing. An ambiguous write stays
uncertain and blocks another request, including after runtime restart. There is
no automatic retry or replay. Another explicit operator click may run computation
again, but existing unresolved-channel rules still prevent another command write.

Current source tests use real spawned workers, SQL, HTTP and local command UDTs,
with injected write/quality failures. They cover unchanged plain-JSON behavior,
declaration checks, permissions, permit/freshness, Apply/logout/enabled-state
changes, journal failure and uncertain restart behavior. These are offline
software checks, not controller or target-station acceptance. Frozen command
checks are recorded separately below.
There is no raw tag-write interface, interactive worker RPC, batch of commands,
replacement PLC client or transfer of HMI service objects to the child.
New builds advertise `python-worker-snapshots-v1` and `python-worker-commands-v1`
alongside the base computation capability. Older computation candidates do not
support these extensions; a manifest capability alone is not qualification proof.

## Source HMI opt-in

Trusted source launch code can pass `worker_handlers=Path(...)` and an optional
`worker_timeout=5.0` to `openhmi.server.create_app`. These are local launch options,
not browser/project settings. Worker startup happens in
the app lifespan on a background thread. Startup errors or catalog-name conflicts
are logged and reported as unavailable without preventing the rest of the HMI
from starting. Shutdown closes the owned worker before other runtime resources.
The source launcher also accepts `--worker-handlers PATH` and
`--worker-timeout SECONDS` (positive and at most 300). For a persistent example:

```powershell
.\.venv\Scripts\openhmi.exe --project .local/worker-example/Line1.openhmi.sqlite3 --worker-handlers examples/worker_hmi.py --worker-timeout 5
```

The path is an explicit trust decision for local Python. The selected module
applies only to the startup project. Switching retires its process and clears the
selection; returning to the original project does not reload Python. A failed
switch preserves the original worker. `--hold-connections` recovery suppresses
both legacy and worker modules for the whole recovery session, including later
project switches. Apply does not start a suppressed worker. Qualified candidate
frozen launchers also accept worker opt-in. The published Alpha 1 predates this
capability; use a current source build rather than the older release.

An imported project's `.hold` file is different from recovery mode: it holds
PLC acquisition until Apply. After reviewing the saved Python, an explicit
`--worker-handlers` selection on a new source launch may start that module while
PLC acquisition stays held. This lets custom action bindings validate before
Apply. Opening/importing the project alone never selects it. Direct source API
callers can make the same deliberate choice with `reviewed_worker_on_hold=True`;
the default `create_app(..., hold_connections=True)` still omits workers.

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
status endpoint never starts/restarts a worker. The Diagnostics page shows phase,
attempts, remaining starts, backoff, configured actions and the pinned source hash.
Faulted actions retain their catalog entries and fail before dispatch on subsequent
attempts. Status errors retain readable data with a warning and disable recovery;
access denial clears worker data. Passive polling never retries a recovery request.

## Explicit recovery in Diagnostics

With `project.edit` permission, use **Restart Python worker** for an eligible
faulted worker. An optional recovery note is recorded in Activity. The parent
requires the current project instance, active revision and attempt count, checks
the lifetime budget/backoff, and journals dispatch before process creation.
Concurrent recovery or operator-action requests are rejected without a queue.
The Apply lock covers authorization and spawn, not the module's initialization;
completion rechecks project and operator identity. Lost/invalid acknowledgements
keep their operation ID visible even after healthy status polling resumes.
Inspect Activity before making another explicit attempt.

Recovery re-executes initialization and registration, not the previous action.
Keep unreconciled equipment effects out of import/registration code. A prepared
denial or journal failure creates no process and consumes no attempt. Once
dispatched, a failed or unconfirmed recovery remains uncertain. An exhausted
budget, closed host or invalid source configuration requires a deliberate runtime
relaunch rather than resetting the budget from the browser.

The HMI adapter pins the selected module's SHA-256 at initial startup. Recovery
rejects changed/unavailable source. The child checks the bytes again before
compiling them directly, bypassing stale timestamp-based bytecode caches. A
changed registration catalog closes the replacement without changing the old
configured catalog. Both cases require review and runtime relaunch; recovery is
not Python hot reload. This pins the selected file, not imported dependencies or
the OS environment, and is not a security sandbox.

`GET /api/python-worker` has a canonical strict status model shared with browser
compatibility tests. `POST /api/python-worker/restart` accepts only the pinned
project instance, expected revision/attempt count and optional note. It cannot
select another source path. Clients preserve audit receipts and never retry the
POST automatically; stale reads cannot overwrite a newer recovery confirmation.

To try a disposable, in-memory HMI with no PLC connection, from the source repo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn examples.worker_hmi:create_worker_app --factory --host 127.0.0.1 --port 8011
```

Open `http://127.0.0.1:8011`, choose **Describe current operator** on a Python
action button and Apply live. A click is recorded in Activity. The
[example](../examples/worker_hmi.py) is ephemeral; stopping it discards its project.
Do not point tests at an existing project library or infer packaged support from
these source instructions.

## Complete backups and reviewed restore

Backups without worker code retain format version 1. A backup containing
`worker-handlers.py` uses version 2, with the same SHA-256 file manifest and size
limits. It may also contain the legacy `handlers.py` and recipe account file.
Older OpenHMI builds, including the current public alpha, cannot import version 2.
The browser framing guard accepts all five known members; server import still
owns version, checksum and SQL validation.

Import saves worker bytes beside the new database as
`<project>.openhmi.worker-handlers.py`, marks them as Python for review, and holds
PLC connections. The existing `handlers_saved_for_review` response flag covers
either Python interface; response schemas are unchanged. Existing or uncertain
companion files block replacement. A failed publication rolls back only its own
unchanged files. No imported Python executes during validation or open.

Export includes the selected worker file's current bytes, or the project's
inactive review companion when no module is selected. Thus re-exporting a held
import preserves its review copy. Optional review links are rejected rather than
followed. The archive does not install dependencies or restore CLI timeout/path
settings; record external dependencies and launch arguments with the deployment.
The manifest checks stored bytes, not that disk source matches code already
loaded in a running process. No hot reload occurs.

After reviewing the restored source, stop the runtime and select that exact file
with `--project <restored-database> --worker-handlers <reviewed-worker-file>` on
the source launcher. Verify worker status/catalog while PLC acquisition remains
held, then deliberately Apply when ready. Do not remove the connection-hold file
to work around missing Python action bindings.

## Windows candidate qualification

### Combined snapshots and commands

On 2026-12-10 the clean-source Windows x64 / CPython 3.14.3 candidate from
`9c21dc4e3a8841a04754ab44d7a980c3f180eb54` passed all four bounded native cases:

| Launch | Full HTTP readiness | Owned processes after exit |
| --- | --- | --- |
| Folder EXE | 2.142 s | 0 |
| Standalone EXE | 3.652 s | 0 |
| Folder manager + installed runtime | 3.635 s | 0 |
| Standalone manager + installed runtime | 4.251 s | 0 |

These are single build-PC observations, including HMI startup, not worker-only
timings or target-station performance guarantees. The worker's unchanged
five-second startup deadline passed in every case. Self-check/preflight also
passed before each case without changing the prepared fixture database.

| Artifact | SHA-256 |
| --- | --- |
| ZIP | `2e4490b9bef9765349ec78be3a29a2c3858f1c8be066e0c51c59a60470c9d4bd` |
| Standalone EXE | `95e360b3f4cbb4d0d24701a8cd2b4c8b7646876f282c8e78c9dea28ed416351f` |

The manifest/archive agree on all 482 payload files. The standalone container
independently matches nine embedded notice/help files. Each actual frozen worker
returns authenticated, declared cached scalar/UDT inputs with zero, false and
multilingual text intact, and unknown-tag bad quality/null value. Write-shaped
ordinary JSON remains inert. One explicit proposal goes through the parent
command service and produces one durable transaction, operation ID and request
sequence. A callback crash leaves the HMI usable; explicit worker recovery
preserves that command without replaying the callback or request.

Both managed cases additionally end only the image-verified owned runtime and
observe the worker exiting on parent-socket loss. One watchdog retry holds
acquisition, omits both Python startup modules, retains the original command as
uncertain and does not resend it. SQL identity/sequence stay unchanged; the local
request tag resets to its initial value rather than being rewritten. All cases
stop normally with exit zero and empty Windows jobs. These fixtures have no PLC
connections; local command writes are not vendor-controller proof.
The existing folder-package security/persistence/backup/restore baseline also
passes on this same candidate.

Use the build/reproduction commands below, adding `--extensions` to each verifier
invocation. Repeat both executable formats with `--managed`, using new work
folders each time. The published Alpha 1 is unchanged; this candidate is a
software qualification record, not a replacement public release or clean-station,
domain-account, controller or endurance acceptance.

### Earlier computation-only candidate

On 2026-12-10, the clean Windows x64 / CPython 3.14.3 candidate from
`d404f22ac855d1d8b8c003d8c6008bb0252d4aa1` passed bounded local checks:

| Artifact | SHA-256 |
| --- | --- |
| ZIP | `3bc48018275eaccd1b4101c4083044b75b9d9f45038f45a7c5658339aed56d7e` |
| Standalone EXE | `5801e39fb6d9e9d3e4884ad12a604f76d533e35e604145fc5ccbdd0771f393c5` |

The ZIP manifest and archive agree on all 482 payload files. The standalone
container independently matches all nine embedded notice/help files. Both
executables pass self-check/preflight; the existing folder-format packaged
security, persistence and backup/restore baseline also passes. Actual
frozen processes in both formats start the selected worker within its unchanged
five-second startup deadline, return the authenticated HMI user, contain a
callback process exit, preserve its uncertain journal record and explicitly
restart without replay. Ctrl+C returns zero and the owned Windows jobs empty.
Observed full HTTP readiness was 3.442 seconds for the folder format and 4.824
seconds for the standalone; these include HMI startup and are not worker-only
timings or target-station performance guarantees.

A real managed installation also passes those checks. Ending only the verified
owned runtime causes its worker to exit after parent-socket loss. One watchdog
retry holds acquisition and omits both startup Python modules. The prior action
is never replayed. Older package manifests cannot opt into worker flags; capable
packages forward the path/deadline only on the initial launch.

Reproduce against new owned, PLC-free fixture folders using the dedicated build
environment (PyInstaller is needed to inspect the standalone container):

```powershell
.\.local\windows-build-env\Scripts\python.exe scripts/build-windows.py --output <new-output> --work <new-build-work> --standalone
.\.local\windows-build-env\Scripts\python.exe scripts/verify-packaged-worker.py --executable <output>/OpenHMI/OpenHMI.exe --archive <output>/OpenHMI-0.1.0a1-windows-x64.zip --work <new-folder-check>
.\.local\windows-build-env\Scripts\python.exe scripts/verify-packaged-worker.py --executable <output>/OpenHMI-0.1.0a1-windows-x64.exe --archive <output>/OpenHMI-0.1.0a1-windows-x64.zip --work <new-standalone-check>
```

Repeat the folder check with `--managed` and another new work folder to exercise
installation and watchdog recovery. Arguments in angle brackets are placeholders.
The drill explicitly selects its own synthetic worker and legacy PID-marker
module; it never loads user modules or configures PLC connections. This candidate
has not replaced the public Alpha 1 assets. Build-PC evidence does not establish
clean-station, Windows/domain, controller or endurance acceptance.

## Remaining integration

The scoped worker-host and snapshot/command qualification in #17 is delivered.
Next is portable control/group/faceplate packaging under #18. Workers still cannot
request live reads or raw HMI tag writes; any future capability needs its own
authorization contract and qualification. Frozen results apply only to their
recorded builds.
The compatibility policy remains explicit opt-in: `register(app)` is in-process;
`register_worker(registry)` receives only JSON/context in the child. There is no
automatic migration or hot reload. Any further tag/command API must keep writes
in the parent's existing authorization, audit and transaction paths, without an
`Application` proxy or replacement PLC clients. Controller, target-station and endurance acceptance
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
