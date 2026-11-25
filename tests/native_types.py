"""Typecheck every bundled native declaration with the real Luau engine."""
import argparse,json,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
from lsp_client import Client
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',required=True,type=Path);args=p.parse_args()
    server=args.server.resolve();definitions=server.parent/'definitions/modules'
    with tempfile.TemporaryDirectory(prefix='xtx native types ') as temp:
        root=Path(temp).resolve();main=root/'main.luau';main.write_text('return {}')
        with Client(server,root,{'index':{'enabled':False}}) as client:
            failures=[];paths=list(definitions.rglob('*.luau'))
            for path in paths:
                client.open(path,path.read_text(encoding='utf8'))
                result=client.request('textDocument/diagnostic',{'textDocument':{'uri':path.as_uri()}})
                errors=[item for item in result.get('items',[]) if item.get('severity')==1]
                if errors:failures.append((str(path.relative_to(definitions)),errors))
            assert not failures,json.dumps(failures,indent=2)
            text='''--!strict
local gfx=require("@luauxtx/gfx")
local font=gfx.loadFont(nil,16)
local width:number=gfx.measureText("hello",font)
local content:string=fs.readSync("file")
local response=http.fetch("https://example.com"):await()
local status:number=response.status
local value:number=Promise.resolve(42):await()
local task=require("@luauxtx/async/task")
task.spawn(function(n:number) print(n) end,42)
'''
            client.open(main,text)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            assert not [i for i in diagnostics['items'] if i.get('severity')==1],diagnostics
            print(f'{len(paths)} native declarations and native globals typechecked successfully')
if __name__=='__main__':main()
