"""Stage a native server and its exact definitions, then create an offline VSIX."""
import argparse,json,os,platform,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',required=True,type=Path);p.add_argument('--target');p.add_argument('--stage-only',action='store_true');args=p.parse_args()
    system={'Windows':'win32','Darwin':'darwin','Linux':'linux'}[platform.system()]
    architecture={'amd64':'x64','x86_64':'x64','arm64':'arm64','aarch64':'arm64'}[platform.machine().lower()]
    target=args.target or f'{system}-{architecture}'
    if target not in {'win32-x64','win32-arm64','linux-x64','linux-arm64','darwin-x64','darwin-arm64'}:p.error('Unsupported platform target')
    executable='luauxtx-lsp'+('.exe' if target.startswith('win32-') else '')
    stage=ROOT/'vscode/bin'/target;stage.mkdir(parents=True,exist_ok=True)
    shutil.copy2(args.server,stage/executable)
    shutil.copytree(ROOT/'definitions',stage/'definitions',dirs_exist_ok=True)
    shutil.copytree(ROOT/'licenses',stage/'licenses',dirs_exist_ok=True)
    for file in ['README.md','LICENSE','CHANGELOG.md','THIRD_PARTY_NOTICES.md']:shutil.copy2(ROOT/file,ROOT/'vscode'/file)
    if args.stage_only:print(stage);return
    npm='npm.cmd' if os.name=='nt' else 'npm'
    subprocess.run([npm,'run','compile'],cwd=ROOT/'vscode',check=True)
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    version=json.loads((ROOT/'vscode/package.json').read_text())['version'];artifact=dist/f'luauxtx-{version}-{target}.vsix'
    native=dist/f'luauxtx-lsp-{version}-{target}.zip'
    with zipfile.ZipFile(native,'w',zipfile.ZIP_DEFLATED) as archive:
        for file in stage.rglob('*'):
            if file.is_file():archive.write(file,file.relative_to(stage).as_posix())
        for name in ['README.md','LICENSE','THIRD_PARTY_NOTICES.md','dependencies.json']:archive.write(ROOT/name,name)
    subprocess.run(['node','node_modules/@vscode/vsce/vsce','package','--target',target,'--out',str(artifact),'--allow-missing-repository'],cwd=ROOT/'vscode',check=True)
    with zipfile.ZipFile(artifact) as archive:
        required=[f'extension/bin/{target}/{executable}',f'extension/bin/{target}/definitions/luauxtx.d.luau',
            'extension/node_modules/vscode-languageclient/lib/node/main.js','extension/out/extension.js']
        for path in required:
            if path not in archive.namelist():raise RuntimeError(f'Incomplete VSIX: missing {path}')
        if any('/src/test/' in name or '/out/test/' in name for name in archive.namelist()):raise RuntimeError('Tests leaked into VSIX')
    print(f'Verified packaged executable, native definitions and client dependencies: {artifact}')
if __name__=='__main__':main()
