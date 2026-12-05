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

    def active(self):
        info = Accounting()
        check(self.kernel.QueryInformationJobObject(self.handle, 1, C.byref(info), C.sizeof(info), None))
        return info.active

    def close(self):
        if self.handle:
            check(self.kernel.CloseHandle(self.handle)); self.handle = None


def console_processes(kernel):
    buffer = (W.DWORD * 256)()
    count = check(kernel.GetConsoleProcessList(buffer, len(buffer)))
    if count > len(buffer): raise RuntimeError('Unexpected console process count')
    return set(buffer[:count])


def runtime_handle(kernel, pid, executable):
    handle = check(kernel.OpenProcess(0x100000 | 0x1000, False, pid))  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
    try:
        path = C.create_unicode_buffer(32768); size = W.DWORD(len(path))
        check(kernel.QueryFullProcessImageNameW(handle, 0, path, C.byref(size)))
        from pathlib import Path
        if Path(path.value).resolve() != executable.resolve(): raise RuntimeError('Unexpected runtime image')
        return handle
    except BaseException:
        kernel.CloseHandle(handle); raise
