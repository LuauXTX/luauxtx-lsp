"""Test the distributed files, optionally after a real isolated VSIX install."""
import argparse,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
from urllib.parse import unquote
sys.dont_write_bytecode=True
from lsp_client import Client
def main():
    p=argparse.ArgumentParser();p.add_argument('--vsix',type=Path);p.add_argument('--editor',type=Path);a=p.parse_args()
    if a.vsix is None:
        archives=list(Path('dist').glob('*.vsix'))
        if len(archives)!=1:p.error('Pass --vsix when dist does not contain exactly one archive')
        a.vsix=archives[0]
    with tempfile.TemporaryDirectory(prefix='xtx installed artifact ') as temp:
        root=Path(temp).resolve();unpacked=root/'unpacked'
        with zipfile.ZipFile(a.vsix.resolve()) as archive:
            for name in archive.namelist():
                path=PurePosixPath(name)
                if path.is_absolute() or '..' in path.parts:raise AssertionError('Unsafe archive path')
            archive.extractall(unpacked)
            assert not any('/out/test/' in name or name.endswith('/.npmrc') or PurePosixPath(name).name.startswith('.env') for name in archive.namelist())
        extension=unpacked/'extension'
        if a.editor:
            env={**os.environ,'ELECTRON_RUN_AS_NODE':'1'}
            # Use VS Code's actual Node CLI entrypoint, rather than opening an
            # interactive workbench with flags only its CLI understands.
            cli=a.editor.resolve().parent/'resources/app/out/cli.js'
            if not cli.is_file():
                candidates=list(a.editor.resolve().parent.glob('*/resources/app/out/cli.js'))
                # During a staged Windows update both builds can be present.
                # Use the same version as the installed launcher without running it.
                launcher=a.editor.resolve().parent/'bin/code.cmd'
                if len(candidates)>1 and launcher.is_file():
                    command=launcher.read_text(encoding='utf8').replace('\\','/')
                    candidates=[p for p in candidates if '../'+p.relative_to(launcher.parent.parent).as_posix() in command]
                if len(candidates)!=1:raise AssertionError('Cannot locate installed VS Code CLI entrypoint')
                cli=candidates[0]
            result=subprocess.run([str(a.editor.resolve()),str(cli),'--install-extension',str(a.vsix.resolve()),'--force','--user-data-dir',str(root/'profile'),'--extensions-dir',str(root/'extensions')],env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=90)
            assert result.returncode==0,result.stdout+result.stderr
            installed=[path for path in (root/'extensions').iterdir() if path.is_dir() and path.name.lower().startswith('luauxtx.luauxtx-')]
            assert len(installed)==1,installed;extension=installed[0]
            print('Actual VSIX installation into an isolated VS Code profile passed')
        assert (extension/'out/extension.js').is_file()
        assert (extension/'node_modules/vscode-languageclient/lib/node/main.js').is_file()
        candidates=list((extension/'bin').glob('*/luauxtx-lsp*'));servers=[path for path in candidates if path.is_file()]
        assert len(servers)==1,servers;server=servers[0];server.chmod(0o755)
        modules=server.parent/'definitions/modules'
        source=Path(__file__).resolve().parents[1]/'definitions/modules'
        assert {p.relative_to(modules) for p in modules.rglob('*.luau')} == {
            p.relative_to(source) for p in source.rglob('*.luau')}
        project=root/'project';project.mkdir();main=project/'main.luau'
        text='''local ffi=require("@xtx/ffi")
local bytes=ffi.alloc(4)
local fs=require("@luauxtx/system/fs")
local utf16=require("@xtx/serde/utf16")
local encoded:buffer=utf16.encode("sample",{bom=true})
local entries=fs.readDir(".",{metadata=true,followSymlinks=false}):await()
local linked:boolean=entries[1].isReparsePoint
local content:string=fs.readSync("file")
return bytes:read(0,4),content'''
        main.write_text(text)
        with Client(server,project,{'index':{'enabled':False}}) as c:
            c.open(main,text)
            result=c.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}});assert not [i for i in result['items'] if i.get('severity')==1],result
            definition=c.request('textDocument/definition',{'textDocument':{'uri':main.as_uri()},'position':{'line':1,'character':18}})
            assert 'ffi.luau' in json.dumps(definition),definition
            assert unquote(root.as_uri()).lower() in unquote(json.dumps(definition)).lower(),definition
        print('Distributed native binary, adjacent API definitions, client dependencies and native navigation passed')
if __name__=='__main__':main()
