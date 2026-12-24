import os, shutil
from pathlib import Path
import sys, subprocess, zipfile
here = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    sys.exit("Supply the Lateralus checkout directory or the official 3.2.0 wheel")
path = Path(sys.argv[1]).resolve()
import uuid
tmp = here / uuid.uuid4().hex
tmp.mkdir()
env = os.environ.copy()
demo = tmp / (uuid.uuid4().hex + '.ltl')
try:
    if path.suffix == '.whl':
        import hashlib
        if hashlib.sha256(path.read_bytes()).hexdigest() != '7cbb20834360cc3b68706e474642f1d42d137bbd3fff76c7007e09393979de85':
            sys.exit("Expected lateralus_lang-3.2.0-py3-none-any.whl")
        with zipfile.ZipFile(path) as z:
            source = z.read(next(k for k in z.namelist() if k.endswith('/stdlib/frame_of_reference.ltl')))
            z.extractall(tmp)
        env["PYTHONPATH"] = str(tmp)
        cmd = [sys.executable, "-m", "lateralus_lang", "run"]
    else:
        env["PYTHONPATH"] = str(path)
        source = (path/'stdlib/frame_of_reference.ltl').read_bytes()
        cmd = [sys.executable,'-m','lateralus_lang','run']
    demo.write_bytes(source + b'\n' + (here/'batch.ltl').read_bytes())
    result = subprocess.run(cmd+[str(demo)],cwd=tmp if path.is_file() else path,env=env,capture_output=True,text=True,timeout=30)
    print(result.stdout,end='')
    if result.stderr: print(result.stderr,file=sys.stderr)
    if result.returncode or result.stdout.strip().splitlines() != ['PASS wire fields'] + ['PASS batch']*8:
        sys.exit('Unexpected output or interpreter failure')
finally:
    shutil.rmtree(tmp)
