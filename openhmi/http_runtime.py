"""Explicit HTTP event-loop selection without global policies or runtime patches."""
import asyncio


def run_http_server(server, *, sockets, http_loop='auto'):
    if http_loop == 'auto':
        return server.run(sockets=sockets)
    if http_loop != 'selector':
        raise ValueError('Unknown HTTP event loop')
    def selector_loop():
        loop = asyncio.SelectorEventLoop()
        asyncio.set_event_loop(loop)
        return loop
    try:
        with asyncio.Runner(loop_factory=selector_loop) as runner:
            return runner.run(server.serve(sockets=sockets))
    finally:
        asyncio.set_event_loop(None)
