"""Runs one of the Saanjh scripts that sit in the saanjh folder beside this file."""
import sys, os
A = sys.argv[sys.argv.index("--") + 1:]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saanjh")
assert A[0] in ("get", "shot", "enc", "card"), A[0]
sys.argv = [A[0], "--"] + A[1:]
exec(compile(open(os.path.join(D, A[0] + ".py"), encoding="utf8").read(), A[0], "exec"), {"__name__": "__main__", "D": D})
