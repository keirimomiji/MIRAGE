"""py -m mirage telemetry            read-only GPU check
   py -m mirage monitor [--app]      read-only GPU/app usage dashboard at http://127.0.0.1:17865
                                     (--app: own window; monitor stops when it is closed)
   py -m mirage run EXP-ID -- CMD...  guarded, human-approved GPU run (records results/)"""
import sys
from dataclasses import asdict

from . import bench, safety, telemetry


def main(argv):
    if argv[:1] == ["telemetry"]:
        s = safety._read(telemetry.read_nvidia_smi)
        action, reason = safety.evaluate(s, safety.Limits())
        print(asdict(s) if s else "telemetry unavailable")
        print(action.value, reason)
        return 0 if action is safety.Action.OK else 1
    if argv[:1] == ["monitor"]:
        from .monitor import serve
        serve(app="--app" in argv)
        return 0
    if len(argv) >= 4 and argv[0] == "run" and argv[2] == "--":
        exp, cmd, limits = argv[1], argv[3:], safety.Limits()
        safety.require_approval(exp, f"{exp}: {' '.join(cmd)}\nLimits: {limits}")
        result = safety.run_guarded(cmd, limits)
        print(f"{result.status} {result.reason} max_temp={result.max_temp_c} -> "
              f"{bench.record(exp, {'cmd': cmd, 'limits': asdict(limits), 'run': asdict(result)})}")
        return 0 if result.status == "completed" and result.returncode == 0 else 1
    print(__doc__)
    return 2


sys.exit(main(sys.argv[1:]))
