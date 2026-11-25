from pathlib import Path
import argparse
import json
import tempfile
import sys
sys.dont_write_bytecode=True
from lsp_client import Client,position

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--server',required=True,type=Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='LuauXTX LSP integration ') as temp:
        root=Path(temp).resolve();package=root/'packages/scope/math';package.mkdir(parents=True)
        entry=package/'init.luau';entry.write_text('''--!strict
local M={}
--- Adds two numbers.
function M.add(a: number,b: number): number return a+b end
return M
''',encoding='utf-8')
        (root/'packages/.xtpkg-imports.json').write_text(json.dumps({'scope/math':{'path':'./scope/math','entry':'init.luau'}}))
        path=root/'main.luau';text='''--!strict
local math = require("scope/math")
local total = math.add(2,3)
local wrong: number = "bad"
''';path.write_text(text)
        config={'platform':{'type':'standard'},'completion':{'enableFragmentAutocomplete':False},'index':{'enabled':True,'maxFiles':1000},'inlayHints':{'variableTypes':True,'parameterNames':'all'}}
        with Client(args.server.resolve(),root,config) as client:
            assert client.initialize['capabilities'].get('completionProvider')
            client.open(path,text)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':path.as_uri()}})
            assert diagnostics['items'],diagnostics
            assert any('number' in item['message'] for item in diagnostics['items']),diagnostics
            hover=client.request('textDocument/hover',{'textDocument':{'uri':path.as_uri()},'position':position(text,'math.add',6)})
            assert 'number' in json.dumps(hover) and 'Adds two numbers' in json.dumps(hover),hover
            definition=client.request('textDocument/definition',{'textDocument':{'uri':path.as_uri()},'position':position(text,'math.add',6)})
            assert 'scope/math/init.luau' in json.dumps(definition).replace('\\','/'),definition
            completing=text+'math.\n';client.change(path,completing,2)
            completion=client.request('textDocument/completion',{'textDocument':{'uri':path.as_uri()},'position':{'line':4,'character':5}})
            assert any(item['label']=='add' for item in completion),completion
            client.change(path,text,3)
            rename=client.request('textDocument/rename',{'textDocument':{'uri':path.as_uri()},'position':position(text,'total',2),'newName':'sum'})
            assert rename['changes'],rename
            semantic=client.request('textDocument/semanticTokens/full',{'textDocument':{'uri':path.as_uri()}})
            assert semantic['data'],semantic
            symbols=client.request('textDocument/documentSymbol',{'textDocument':{'uri':path.as_uri()}})
            assert symbols,symbols
            hints=client.request('textDocument/inlayHint',{'textDocument':{'uri':path.as_uri()},'range':{'start':{'line':0,'character':0},'end':{'line':4,'character':0}}})
            assert hints,hints
            native='''--!strict
local fs=require("@luauxtx/system/fs")
local value: string=fs.readSync("hello")
local cwd: string=process.cwd()
fs.
''';client.change(path,native,4)
            completion=client.request('textDocument/completion',{'textDocument':{'uri':path.as_uri()},'position':{'line':4,'character':3}})
            assert any(item['label']=='readSync' for item in completion),completion
            print('LSP foundation integration passed: diagnostics, package inference/completion/navigation, rename, tokens, hints, native APIs')

if __name__=='__main__':main()
