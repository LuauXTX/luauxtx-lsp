"""Create/update a draft release only after CI builds. Never publish it."""
import hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
tag=os.environ.get('RELEASE_TAG','');version=json.loads((ROOT/'vscode/package.json').read_text())['version']
if not re.fullmatch(r'v\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?',tag) or tag!='v'+version:raise SystemExit('Run this workflow on the matching version tag')
if json.loads((ROOT/'dependencies.json').read_text())['version']!=version:raise SystemExit('Version metadata differs')
artifacts=sorted(path for path in (ROOT/'dist').rglob('*') if path.suffix in {'.zip','.vsix'})
if not artifacts:raise SystemExit('No tested build artifacts were downloaded')
if len({path.name for path in artifacts})!=len(artifacts):raise SystemExit('Duplicate release asset filenames')
checksums=ROOT/'dist/SHA256SUMS.txt';checksums.write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n' for path in artifacts),encoding='utf8')
existing=subprocess.run(['gh','release','view',tag,'--json','isDraft'],cwd=ROOT,capture_output=True,text=True)
if existing.returncode==0:
    if not json.loads(existing.stdout)['isDraft']:raise SystemExit('Refusing to modify a published release')
else:subprocess.run(['gh','release','create',tag,'--draft','--verify-tag','--title','LuauXTX language tools '+version,'--notes-file','CHANGELOG.md'],cwd=ROOT,check=True)
subprocess.run(['gh','release','upload',tag,'--clobber',*map(str,artifacts),str(checksums)],cwd=ROOT,check=True)
