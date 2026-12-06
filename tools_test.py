import subprocess, sys
r = subprocess.run([sys.executable, 'check_size.py'], capture_output=True, text=True)
print(r.stdout.strip())
sys.exit(r.returncode)