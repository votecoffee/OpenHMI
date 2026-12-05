"""Loopback JSON requests and bounded readiness waits for owned runtime drills."""
import json
import time
import urllib.request


def request(port, path, data=None, method=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    body = json.dumps(data).encode() if data is not None else None
    with opener.open(urllib.request.Request(f'http://127.0.0.1:{port}' + path, body,
                     {'Content-Type': 'application/json'}, method=method), timeout=3) as response:
        return json.load(response)


def wait_until(condition, seconds, label):
    deadline = time.monotonic() + seconds
    while True:
        result = condition()
        if result: return result
        if time.monotonic() >= deadline: raise TimeoutError(label + ' exceeded its deadline')
        time.sleep(.1)
