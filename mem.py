"""Peak memory of a process that uses one implementation: python mem.py original|blood|none."""
import resource, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench as X
m = {"original": X.O, "blood": X.B, "none": None}[sys.argv[1]]
a = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
if m:
    for name, loops, make in X.CASES[8:]:
        if len(sys.argv) < 3 or sys.argv[2] in name: f = make(m); f(); f()
print(sys.argv[1], sys.argv[2:] , "before", a // 1024, "KB  peak", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "KB")
