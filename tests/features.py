"""Regression tests over the actual stdio server, filesystem and Luau AST."""
import argparse,json,tempfile,sys,subprocess,time
from pathlib import Path
sys.dont_write_bytecode=True
from lsp_client import Client,position
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',required=True,type=Path);a=p.parse_args();server=a.server.resolve()
    with tempfile.TemporaryDirectory(prefix='xtx features ') as temp:
        root=Path(temp).resolve();package=root/'packages/scope/widget/src';package.mkdir(parents=True)
        (package/'init.luau').write_text('return {add=function(a:number,b:number):number return a+b end}')
        (package/'next.luau').write_text('return {updated=function():string return "new" end}')
        mapping=root/'packages/.xtpkg-imports.json'
        def install(entry):mapping.write_text(json.dumps({'scope/widget':{'path':'./scope/widget','entry':'src/'+entry}}))
        install('init.luau');main=root/'main.luau';main.write_text('')
        config={'index':{'enabled':True,'maxFiles':1000},'completion':{'enableFragmentAutocomplete':False,'imports':{'enabled':True,'suggestRequires':True}},'xtxAnalysisMode':'strict'}
        with Client(server,root,config) as c:
            version=0
            def change(text):
                nonlocal version
                version+=1
                if version==1:c.open(main,text)
                else:c.change(main,text,version)
            def request(method,text,needle,offset=0,**kwargs):
                deadline=time.monotonic()+10
                while True:
                    try:return c.request('textDocument/'+method,{'textDocument':{'uri':main.as_uri()},'position':position(text,needle,offset),**kwargs})
                    except RuntimeError as error:
                        if 'indexing is in progress' not in str(error) or time.monotonic()>deadline:raise
                        time.sleep(.01)
            text='--!strict\nlocal widget=require("scope/widget")\nlocal total=widget.add(1,2)\nprint(total)\n';change(text)
            refs=request('references',text,'total',2,context={'includeDeclaration':True});assert len(refs)==2,refs
            signature=request('signatureHelp',text,'add(1,',6);assert signature['signatures'] and 'number' in json.dumps(signature),signature
            try:request('rename',text,'widget.add',9,newName='sum')
            except RuntimeError as error:assert 'installed package' in str(error),error
            else:raise AssertionError('Rename modified installed package')
            # Import suggestions use the package name, not its src/init basename.
            text='--!strict\nwidg';change(text)
            items=request('completion',text,'widg',4)
            candidates=[i for i in items if i['label']=='widget' and 'additionalTextEdits' in i]
            assert candidates and 'scope/widget' in json.dumps(candidates),items
            text='--!strict\nlocal alias=require("scope/widget")\nwidg';change(text)
            items=request('completion',text,'widg',4)
            assert not [i for i in items if i['label']=='widget' and i.get('additionalTextEdits')],items
            # Real AST unknown-symbol code action inserts an installed import.
            text='--!strict\nwidget.add(1,2)';change(text)
            diagnostics=c.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            actions=c.request('textDocument/codeAction',{'textDocument':{'uri':main.as_uri()},'range':{'start':{'line':1,'character':0},'end':{'line':1,'character':6}},'context':{'diagnostics':diagnostics['items']}})
            assert any('scope/widget' in json.dumps(action.get('edit',{})) for action in actions),actions
            text='--!strict\ngf';change(text)
            items=request('completion',text,'gf',2)
            assert any(i['label']=='gfx' and '@luauxtx/gfx' in json.dumps(i.get('additionalTextEdits',[])) for i in items),items
            # Require-string suggestions must contain actual runtime spellings.
            for prefix in ('@xtx/', '@luauxtx/'):
                typed=prefix+'ff'
                text=f'local module=require("{typed}")';change(text)
                items=request('completion',text,typed,len(typed))
                assert any(i['label']==prefix+'ffi' and i['textEdit']['newText']==prefix+'ffi' for i in items),items
            text='ff';change(text)
            items=request('completion',text,'ff',2)
            assert any(i['label']=='ffi' and '@luauxtx/ffi' in json.dumps(i.get('additionalTextEdits',[])) for i in items),items
            text='local native=require("@xtx/ffi")\nff';change(text)
            items=request('completion',text,'\nff',3)
            assert not any(i['label']=='ffi' and i.get('additionalTextEdits') for i in items),items
            for expr,expected in [('native.',{'alloc','load'}),('native.alloc(4):',{'read','write','free'}),('native.load("example.dll"):',{'bind'})]:
                text='local native=require("@xtx/ffi")\n'+expr;change(text)
                items=request('completion',text,expr,len(expr))
                assert expected <= {i['label'] for i in items},items
            text='local ffi=require("@xtx/ffi")\nlocal lib=ffi.load("example.dll")\nlib:bind("add", {args={"i32","i32"},returns="i32"})';change(text)
            hover=request('hover',text,'ffi.load',6)
            assert '--allow-ffi' in json.dumps(hover),hover
            signature=request('signatureHelp',text,'bind("add", ',12)
            assert 'ffi.Signature' in json.dumps(signature) and 'string' in json.dumps(signature),signature
            for module,expected in [('system/path',{'absolute','relative','parts','normalize','join'}),
                                    ('system/fs',{'checkPath','lstat','realpath','readDir','stat','rename','write'}),
                                    ('system/os',{'platform','arch','version','knownFolder','time'}),
                                    ('system/registry',{'open','create','deleteKey'}),
                                    ('assets',{'read','list','exists','extract'}),
                                    ('process',{'executable','bundle','elevate','isElevated','readLine'}),
                                    ('serde/utf16',{'encode','decode'}),
                                    ('serde/json',{'null','pretty','decode','encode','emptyObject','object','isArray'})]:
                text=f'local api=require("@xtx/{module}")\napi.';change(text)
                items=request('completion',text,'api.',4)
                assert expected <= {i['label'] for i in items},items
            text='local path=require("@luauxtx/system/path")\npath.relative("src", "src/main.luau")';change(text)
            signature=request('signatureHelp',text,'relative("src", ',16)
            assert len(signature['signatures'][0]['parameters'])==2,signature
            text='local module=require("scope/w")';change(text)
            items=request('completion',text,'scope/w',7);assert any(i['label']=='scope/widget' for i in items),items
            (root/'sibling.luau').write_text('return 1')
            text='local module=require("./sib")';change(text)
            items=request('completion',text,'./sib',5);assert any(i['label']=='./sibling' for i in items),items
            # Updating the map must refresh an existing require without reopening.
            text='local widget=require("scope/widget")\nwidget.';change(text)
            items=request('completion',text,'widget.',7);assert any(i['label']=='add' for i in items),items
            install('next.luau');c.notify('workspace/didChangeWatchedFiles',{'changes':[{'uri':mapping.as_uri(),'type':2}]})
            items=request('completion',text,'widget.',7);assert any(i['label']=='updated' for i in items) and not any(i['label']=='add' for i in items),items
            # UTF-16 range edits after a supplementary Unicode codepoint.
            text='local emoji="😀"; local value:number=1\nprint(value)';change(text)
            line=text.splitlines()[0];start=line.index('=1')+1;character=len(line[:start].encode('utf-16-le'))//2
            version+=1;c.notify('textDocument/didChange',{'textDocument':{'uri':main.as_uri(),'version':version},'contentChanges':[{'range':{'start':{'line':0,'character':character},'end':{'line':0,'character':character+1}},'text':'"bad"'}]})
            result=c.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}});assert any('number' in i['message'] for i in result['items']),result
            # Out-of-order buffer versions cannot overwrite the new document.
            c.change(main,'return 1',version-1)
            result=c.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}});assert any('number' in i['message'] for i in result['items']),result
            print('LSP regressions passed: references, signatures, protected rename, autoimports, quick fixes, require strings, map refresh, UTF-16 and stale versions')
    for headers in [b'Content-Length: -1\r\n\r\n',b'Content-Length: 999999999999\r\n\r\n',b'Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}',b'X'*5000+b'\r\n']:
        result=subprocess.run([str(server),'lsp'],input=headers,capture_output=True,timeout=10)
        assert result.returncode==1,(result.returncode,result.stderr)
    print('Malformed/oversized protocol frames rejected without panic')
if __name__=='__main__':main()
