"""Refresh or verify extension checksums from repository root."""
from pathlib import Path
import hashlib,json,sys
root=Path('TROVIAN.extension')
files=[dict(path=p.relative_to(root).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
       for p in sorted(root.rglob('*'),key=lambda p:p.as_posix())
       if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc']
target=Path('manifest.json')
if '--verify' in sys.argv:
    if json.loads(target.read_text())!=files: raise SystemExit('Manifest mismatch')
else:
    target.write_text(json.dumps(files,indent=2)+'\n')
print('Extension files:',len(files))
