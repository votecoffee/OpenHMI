"""Owned Windows job/console handles for the contributor shutdown drill."""
import ctypes as C
from ctypes import wintypes as W
import sys


class BasicLimits(C.Structure):
    _fields_ = [('process_time', C.c_int64), ('job_time', C.c_int64), ('flags', W.DWORD),
                ('minimum', C.c_size_t), ('maximum', C.c_size_t), ('processes', W.DWORD),
                ('affinity', C.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]


class ExtendedLimits(C.Structure):
    _fields_ = [('basic', BasicLimits), ('io', C.c_uint64 * 6), ('memory', C.c_size_t * 4)]


class Accounting(C.Structure):
    _fields_ = [('times', C.c_int64 * 4), ('faults', W.DWORD), ('total', W.DWORD),
                ('active', W.DWORD), ('terminated', W.DWORD)]


def api():
    if sys.platform != 'win32': raise RuntimeError('This drill requires Windows')
    kernel = C.WinDLL('kernel32', use_last_error=True)
    signatures = {
        'CreateJobObjectW': ([C.c_void_p, W.LPCWSTR], W.HANDLE),
        'SetInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
        'QueryInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL),
        'AssignProcessToJobObject': ([W.HANDLE, W.HANDLE], W.BOOL),
        'CloseHandle': ([W.HANDLE], W.BOOL),
        'GetConsoleProcessList': ([C.POINTER(W.DWORD), W.DWORD], W.DWORD),
        'SetConsoleCtrlHandler': ([C.c_void_p, W.BOOL], W.BOOL),
        'GenerateConsoleCtrlEvent': ([W.DWORD, W.DWORD], W.BOOL),
        'OpenProcess': ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        'WaitForSingleObject': ([W.HANDLE, W.DWORD], W.DWORD),
        'TerminateProcess': ([W.HANDLE, W.UINT], W.BOOL),
        'QueryFullProcessImageNameW': ([W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)], W.BOOL),
    }
    for name, (arguments, result) in signatures.items():
        function = getattr(kernel, name); function.argtypes = arguments; function.restype = result
    return kernel


def check(value):
    if not value: raise C.WinError(C.get_last_error())
    return value


class OwnedJob:
    def __init__(self):
        self.kernel = api(); self.handle = check(self.kernel.CreateJobObjectW(None, None))
        limits = ExtendedLimits(); limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE
        try: check(self.kernel.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)))
        except BaseException:
            self.close(); raise

    def assign(self, process):
        check(self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)))

    def accounting(self):
        info = Accounting()
        check(self.kernel.QueryInformationJobObject(self.handle, 1, C.byref(info), C.sizeof(info), None))
        return {'active': info.active, 'total': info.total, 'terminated': info.terminated}

    def active(self):
        return self.accounting()['active']

    def close(self):
        if self.handle:
            check(self.kernel.CloseHandle(self.handle)); self.handle = None


def console_processes(kernel):
    buffer = (W.DWORD * 256)()
    count = check(kernel.GetConsoleProcessList(buffer, len(buffer)))
    if count > len(buffer): raise RuntimeError('Unexpected console process count')
    return set(buffer[:count])


def runtime_handle(kernel, pid, executable, terminate=False):
    handle = check(kernel.OpenProcess(0x100000 | 0x1000 | (1 if terminate else 0), False, pid))  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
    try:
        path = C.create_unicode_buffer(32768); size = W.DWORD(len(path))
        check(kernel.QueryFullProcessImageNameW(handle, 0, path, C.byref(size)))
        from pathlib import Path
        if Path(path.value).resolve() != executable.resolve(): raise RuntimeError('Unexpected runtime image')
        return handle
    except BaseException:
        kernel.CloseHandle(handle); raise


def run_controller(script, work, config, timeout=90):
    """Gate a hidden controller on owned-job assignment and retain its outcome."""
    import json
    import os
    from pathlib import Path
    import subprocess
    import time
    work = Path(work)
    job_file = work / 'job.json'; job_file.write_text(json.dumps(config), encoding='utf-8')
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith('OPENHMI')}
    env['PATH'] = str(Path(os.environ['SystemRoot']) / 'System32')
    env.pop('PYTHONHOME', None); env.pop('PYTHONPATH', None)
    startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow = 0
    scope = OwnedJob(); child = None
    try:
        with (work / 'controller.log').open('wb') as log:
            child = subprocess.Popen([getattr(sys, '_base_executable', sys.executable), str(Path(script).resolve()), '--worker', str(job_file)],
                cwd=work, env=env, stdout=log, stderr=log, creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)
            scope.assign(child); (work / 'job-assigned').touch()
            code = child.wait(timeout=timeout)
        report = json.loads((work / 'worker-report.json').read_text(encoding='utf-8'))
        deadline = time.monotonic() + 3
        while scope.active() and time.monotonic() < deadline: time.sleep(.05)
        report['owned_job_active_after_exit'] = scope.active()
        report['owned_job_total_processes'] = scope.accounting()['total']
        (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        assert code == 0 and report['owned_job_active_after_exit'] == 0, report
        return report
    finally:
        scope.close()
        if child is not None:
            if child.poll() is None: child.kill()
            child.wait(timeout=15)
