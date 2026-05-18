import subprocess
import tempfile
import os
import time
import signal
import resource
import textwrap

# ─── Constants ────────────────────────────────────────────────────────────────

CPU_TIME_LIMIT    = 5          # seconds (RLIMIT_CPU)
WALL_TIME_LIMIT   = 6          # seconds (subprocess wall-clock, slightly above CPU limit)
VIRTUAL_MEM_LIMIT = 256        # MB  — raised so CPython itself doesn't hit the ceiling
DATA_MEM_LIMIT    = 64         # MB  — actual heap cap for user code
STACK_LIMIT       = 8          # MB
FILE_SIZE_LIMIT   = 1          # MB
MAX_OPEN_FILES    = 1024
MAX_PROCESSES     = 64         # allows Node.js worker threads / libuv pool
MAX_OUTPUT_BYTES  = 512 * 1024 # 512 KB — stdout/stderr cap

# Human-readable labels for signals that commonly kill sandboxed code
SIGNAL_LABELS = {
    signal.SIGKILL:  "Process killed (out of memory or force-killed)",
    signal.SIGSEGV:  "Segmentation fault (memory violation)",
    signal.SIGXCPU:  "CPU time limit exceeded",
    signal.SIGXFSZ:  "File size limit exceeded",
    signal.SIGBUS:   "Bus error (bad memory access)",
    signal.SIGFPE:   "Floating point exception (division by zero?)",
}

# Network-blocking prelude injected at the top of every submission
# Monkey-patches socket so any attempt to connect raises immediately.
PYTHON_NETWORK_BLOCK_PRELUDE = textwrap.dedent("""\
    import socket as _socket
    _real_socket = _socket.socket
    class _BlockedSocket(_real_socket):
        def __init__(self, *a, **kw):
            raise PermissionError("Network access is disabled in the sandbox")
    _socket.socket = _BlockedSocket

""")

JS_NETWORK_BLOCK_PRELUDE = textwrap.dedent("""\
    const net = require('net');
    const tls = require('tls');
    const http = require('http');
    const https = require('https');

    const block = (name) => {
        throw new Error(`Network access via ${name} is disabled in the sandbox`);
    };

    net.Socket.prototype.connect = function() { block('net.Socket'); };
    net.connect = function() { block('net.connect'); };
    net.createConnection = function() { block('net.createConnection'); };
    tls.connect = function() { block('tls.connect'); };
    tls.createSecureContext = function() { block('tls.createSecureContext'); };
    http.request = function() { block('http.request'); };
    http.get = function() { block('http.get'); };
    https.request = function() { block('https.request'); };
    https.get = function() { block('https.get'); };

""")

# ─── Resource limits (applied inside the child process) ───────────────────────

def _apply_resource_limits(language: str = "python"):
    def _mb(n): return n * 1024 * 1024

    # CPU time: hard + soft both 5 s
    resource.setrlimit(resource.RLIMIT_CPU,   (CPU_TIME_LIMIT,    CPU_TIME_LIMIT))
    
    # Virtual address space
    # Python needs ~20–30 MB just to start, but Node needs significantly more (~768MB)
    if language == "python":
        virt_limit = VIRTUAL_MEM_LIMIT
    else:
        virt_limit = 768 # MB
    resource.setrlimit(resource.RLIMIT_AS,    (_mb(virt_limit), _mb(virt_limit)))
    
    # Heap / data segment: 64 MB — tight cap on actual user allocations
    resource.setrlimit(resource.RLIMIT_DATA,  (_mb(DATA_MEM_LIMIT),    _mb(DATA_MEM_LIMIT)))
    # Stack
    resource.setrlimit(resource.RLIMIT_STACK, (_mb(STACK_LIMIT),        _mb(STACK_LIMIT)))
    # Max file size written to disk
    resource.setrlimit(resource.RLIMIT_FSIZE, (_mb(FILE_SIZE_LIMIT),    _mb(FILE_SIZE_LIMIT)))
    # Open file descriptors
    resource.setrlimit(resource.RLIMIT_NOFILE, (MAX_OPEN_FILES, MAX_OPEN_FILES))
    
    # Child processes (prevents fork bombs)
    # Node.js requires multiple threads which are counted as processes on Linux
    if language == "python":
        resource.setrlimit(resource.RLIMIT_NPROC, (MAX_PROCESSES, MAX_PROCESSES))
    # For JavaScript, we skip setting RLIMIT_NPROC for now due to environment-specific issues with Node.js worker threads
    
    # No core dumps
    resource.setrlimit(resource.RLIMIT_CORE,  (0, 0))

# ─── Output helpers ───────────────────────────────────────────────────────────

def _truncate(text: str, limit: int = MAX_OUTPUT_BYTES) -> tuple[str, bool]:
    """Return (possibly-truncated text, was_truncated)."""
    encoded = text.encode()
    if len(encoded) <= limit:
        return text, False
    return encoded[:limit].decode(errors="replace") + "\n... [output truncated]", True

def _decode_returncode(code: int) -> str:
    """Turn a negative returncode (killed by signal) into a readable message."""
    if code >= 0:
        return f"Exited with code {code}"
    sig = -code
    try:
        sig_enum = signal.Signals(sig)
        return SIGNAL_LABELS.get(sig_enum, f"Killed by signal {sig} ({sig_enum.name})")
    except ValueError:
        return f"Killed by signal {sig}"

# ─── Main executor ────────────────────────────────────────────────────────────

def execute_code(language: str, code: str, stdin_data: str = "") -> dict:
    """
    Execute code in a restricted subprocess.

    Parameters
    ----------
    language   : "python" | "javascript"
    code       : Source code to run.
    stdin_data : Optional string to pass as stdin.

    Returns
    -------
    dict with keys:
        status       : "success" | "error"
        output       : stdout text (on success) or error description (on error)
        stderr       : raw stderr from the process (always present)
        exit_code    : raw integer returncode
        wall_time_ms : wall-clock execution time in milliseconds
        truncated    : True if output was cut off at MAX_OUTPUT_BYTES
    """
    if language == "python":
        command = ["python3"]
        suffix = ".py"
        sandboxed_code = PYTHON_NETWORK_BLOCK_PRELUDE + code
    elif language == "javascript":
        command = ["node"]
        suffix = ".js"
        sandboxed_code = JS_NETWORK_BLOCK_PRELUDE + code
    else:
        return {
            "status": "error",
            "output": f"Unsupported language: {language}",
            "stderr": "",
            "exit_code": None,
            "wall_time_ms": 0,
            "truncated": False,
            "reason": "unsupported_language"
        }

    tmp_path = None
    start_time = time.monotonic()
    sandbox_dir = None

    try:
        # Write to a dedicated sandbox temp dir for easier auditing
        sandbox_dir = tempfile.mkdtemp(prefix="sandbox_")
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=suffix, dir=sandbox_dir)
        with os.fdopen(tmp_fd, "w") as f:
            f.write(sandboxed_code)

        result = subprocess.run(
            command + [tmp_path],
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=WALL_TIME_LIMIT,
            preexec_fn=lambda: _apply_resource_limits(language),
        )

        wall_ms = int((time.monotonic() - start_time) * 1000)

        stdout, stdout_truncated = _truncate(result.stdout)
        stderr, _                = _truncate(result.stderr)

        if result.returncode != 0:
            reason = _decode_code_error(result.returncode, stderr)
            return {
                "status":       "error",
                "output":       stderr or reason,
                "stderr":       stderr,
                "exit_code":    result.returncode,
                "wall_time_ms": wall_ms,
                "truncated":    False,
                "reason":       reason,
            }

        return {
            "status":       "success",
            "output":       stdout,
            "stderr":       stderr,
            "exit_code":    0,
            "wall_time_ms": wall_ms,
            "truncated":    stdout_truncated,
        }

    except subprocess.TimeoutExpired:
        wall_ms = int((time.monotonic() - start_time) * 1000)
        return {
            "status":       "error",
            "output":       f"Wall-clock time limit exceeded ({WALL_TIME_LIMIT}s)",
            "stderr":       "",
            "exit_code":    None,
            "wall_time_ms": wall_ms,
            "truncated":    False,
            "reason":       "TLE",
        }

    except Exception as e:
        return {
            "status":       "error",
            "output":       str(e),
            "stderr":       "",
            "exit_code":    None,
            "wall_time_ms": int((time.monotonic() - start_time) * 1000),
            "truncated":    False,
            "reason":       "internal_error",
        }

    finally:
        # Clean up temp file and sandbox dir
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        try:
            if sandbox_dir and os.path.exists(sandbox_dir):
                os.rmdir(sandbox_dir)
        except OSError:
            pass

def _decode_code_error(returncode: int, stderr: str) -> str:
    """Try to determine the human-readable reason for failure."""
    if returncode < 0:
        return _decode_returncode(returncode)
    
    # Common exit codes
    if returncode == 1:
        if "Memory limit exceeded" in stderr or "heap out of memory" in stderr.lower():
            return "Memory limit exceeded"
    
    return _decode_returncode(returncode)