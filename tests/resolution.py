"""Independent roots, native precedence, canonical buffers and cancellation."""
import argparse,json,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
from lsp_client import Client,position
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='xtx roots ') as temp:
        base=Path(temp).resolve();roots=[]
        for name,field in [('first','fromFirst'),('second','fromSecond')]:
            root=base/name;package=root/'packages/pkg';package.mkdir(parents=True)
            (package/'init.luau').write_text(f'return {{{field}=true}}')
            other=root/'packages/_r/hash/pkg';other.mkdir(parents=True)
            (other/'init.luau').write_text('return {qualifiedOnly=true}')
            (root/'packages/.xtpkg-imports.json').write_text(json.dumps({
                'pkg':{'path':'./pkg','entry':'init.luau'},
                'other:pkg':{'path':'./_r/hash/pkg','entry':'init.luau'},
            }))
            (root/'main.luau').write_text('');roots.append(root)
        with Client(a.server.resolve(),roots[0],{'index':{'enabled':False}},[roots[1]]) as c:
            for root,field in zip(roots,['fromFirst','fromSecond']):
                main=root/'main.luau';text='local package=require("pkg")\npackage.';c.open(main,text)
                items=c.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':1,'character':8}})
                assert any(i['label']==field for i in items),items
            qualified=roots[0]/'qualified.luau';qualified.write_text('')
            c.open(qualified,'local package=require("other:pkg")\npackage.')
            items=c.request('textDocument/completion',{'textDocument':{'uri':qualified.as_uri()},'position':{'line':1,'character':8}})
            assert any(i['label']=='qualifiedOnly' for i in items) and not any(i['label']=='fromFirst' for i in items),items
            root=roots[0];main=root/'main.luau';(root/'system').mkdir();(root/'system/fs.luau').write_text('return {localOverride=true}')
            text='local fs=require("system/fs")\nfs.';c.change(main,text,2)
            items=c.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':1,'character':3}})
            assert any(i['label']=='localOverride' for i in items) and not any(i['label']=='readSync' for i in items),items
            text='local fs=require("@xtx/system/fs")\nfs.';c.change(main,text,3)
            items=c.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':1,'character':3}})
            assert any(i['label']=='readSync' for i in items) and not any(i['label']=='localOverride' for i in items),items
            # Imported aliases refer to the open buffer, not stale disk content.
            library=root/'library.luau';library.write_text('return {disk=true}')
            c.open(library,'return {unsaved=true}')
            text='local module=require("./system/../library")\nmodule.';c.change(main,text,4)
            items=c.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':1,'character':7}})
            assert any(i['label']=='unsaved' for i in items) and not any(i['label']=='disk' for i in items),items
            params={'textDocument':{'uri':main.as_uri()},'position':{'line':0,'character':7}}
            cancelled=0
            for _ in range(10):
                c.next_id+=1;identity=c.next_id;c.send({'id':identity,'method':'textDocument/hover','params':params})
                c.notify('$/cancelRequest',{'id':identity});assert c.request('textDocument/hover',params)
                response=c.pending.pop(identity)
                if 'error' in response:assert response['error']['code']==-32800,response;cancelled+=1
                else:assert response.get('result'),response # Already finished before cancellation arrived.
            # Unresolved require diagnostics contain the requested identity.
            text='local package=require("missing/pkg")\nreturn package';c.change(main,text,5)
            result=c.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            assert any('missing/pkg' in i['message'] for i in result['items']),result
            print(f'Multi-root isolation, native/relative precedence, canonical unsaved buffers and cancellation passed ({cancelled}/10 requests cancelled before completion)')
if __name__=='__main__':main()
