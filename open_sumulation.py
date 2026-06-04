"""
Helper script to import the copied module and print its source.
Run: python3 open_sumulation.py
"""
import inspect
import sumulation_port_manage as spm

print("Module imported: sumulation_port_manage")
print("Available symbols:", [k for k in dir(spm) if not k.startswith("__")])

# Print first 300 lines of source to avoid flooding
src = inspect.getsource(spm)
lines = src.splitlines()
print('\n'.join(lines[:300]))
