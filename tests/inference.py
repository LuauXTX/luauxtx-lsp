"""Regression cases against the real C++ language server."""
import argparse
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote
from lsp_client import Client,position

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--server',type=Path,required=True)
    server=parser.parse_args().server.resolve()
    with tempfile.TemporaryDirectory(prefix='inference ') as directory:
        root=Path(directory).resolve()
        a=root/'a.luau'
        a.write_text('export type Entry={name:string}\nreturn {value=42,onlyA=true}')
        (root/'b.luau').write_text('return {value="text",onlyB=true}')
        (root/'cached.luau').write_text('local env=getfenv(0)\nif env.cached then return env.cached end\nlocal result={}\nresult.create=function() end\nreturn result')
        main=root/'main.luau'
        main.write_text('')
        doc={'textDocument':{'uri':main.as_uri()}}
        for opts in [{'enabled':False},{'enabled':True},{'enabled':True,'instructionBudget':1}]:
            settings={'xtxEvaluation':opts,'index':{'enabled':False}}
            with Client(server,root,settings) as c:
                version=1
                c.open(main,'',version)
                def change(body):
                    nonlocal version
                    version+=1
                    c.change(main,'--!strict\n'+body,version)
                    result=c.request('textDocument/diagnostic',doc,timeout=6)
                    return [d for d in result.get('items',[]) if d.get('severity')==1]
                def hover(body,term='result ='):
                    pos=position('--!strict\n'+body,term)
                    return c.request('textDocument/hover',dict(doc,position=pos))['contents']['value']
                def clean(body):
                    errors=change(body)
                    assert not errors,(body,errors)
                clean('''local mod=require("./a")
local entries:{mod.Entry}={{name="123_abc"}}
table.sort(entries,function(x,y) return x.name < y.name end)
local function pair<T>(first:T,second:T):(T,T) return first,second end
for _,entry in entries do
    local timestamp,id=entry.name:match("^(.-)_(.+)$")
    if not timestamp or not id then return end
    local a:string,b:string=pair(timestamp,id:sub(1,8))
    print(a,b)
end
local function use(callback:(string)->number) return callback("text") end
local count:number=use(function(s) return #s end)''')
                version+=1
                text='local module=require("./cached")\nmodule.'
                c.change(main,text,version)
                items=c.request('textDocument/completion',dict(doc,position=position(text,'module.',7)))
                assert any(i['label']=='create' for i in items),items
                for body in [
                    'local path="./a"\nlocal result = require(path)',
                    'local path="./"\nlocal result = require(path.."a")',
                    'local map={x="./a",y="./b"}\nlocal result = require(map.x)',
                    'local map={"./a","./b"}\nlocal result = require(map[1])',
                    'local result = require(if true then "./a" else "./missing")',
                ]:
                    clean(body+'\nlocal x:number=result.value')
                    assert 'onlyA' in hover(body),hover(body)
                    assert change(body+'\nlocal bad:string=result.value'),body
                for expr in ['if process.argv[3]=="x" then "./a" else "./b"','map[process.argv[3]]']:
                    body='local map={x="./a",y="./b"}\nlocal result = require('+expr+')'
                    clean(body+'\nlocal typed:number|string=result.value')
                    info=hover(body)
                    assert 'onlyA' in info and 'onlyB' in info,info
                    assert change(body+'\nlocal wrong:number=result.value')
                for body in [
                    'local result = require(process.argv[3])',
                    'local path="./a"\npath=process.argv[3]\nlocal result = require(path)',
                    'local t={k="./a"}\nt.k=process.argv[3]\nlocal result = require(t.k)',
                ]:
                    clean(body)
                    assert 'any' in hover(body),hover(body)
                for bad in ['require("./missing")','require("./".."missing")','require()','require(false)',
                    'local x:number="wrong"',
                    'local t:{{name:string}}={}\ntable.sort(t,function(a,b) return a.missing<b.name end)',
                    'local _,id=process.argv[3]:match("^(.-)_(.+)$")\nprint(id:sub(1))']:
                    assert change(bad),bad
                fn='local function get(name:string) return "./"..name end\nlocal result = require(get("a"))'
                clean(fn)
                active=opts=={'enabled':True}
                info=hover(fn)
                assert ('onlyA' in info if active else 'any' in info),info
                if not active:continue
                selector='local function pick() return "x" end\nlocal map={x="./a",y="./b"}\nlocal result = require(map[pick()])'
                clean(selector)
                assert 'onlyA' in hover(selector) and 'onlyB' not in hover(selector)
                body='local result = require("./".."a")'
                clean(body)
                locations=c.request('textDocument/definition',dict(doc,position=position('--!strict\n'+body,'"./"',1)))
                assert any(unquote(item['uri']).casefold()==unquote(a.as_uri()).casefold() for item in locations),locations
                for call in ['get("b")','string.lower("./B")','("./B"):lower()',
                             '(function() local t={"a","b"} return "./"..t[1+1] end)()']:
                    body=fn.replace('get("a")',call)
                    clean(body)
                    assert 'onlyB' in hover(body),(body,hover(body))
                assert change(fn.replace('get("a")','get("missing")'))
                # Same call text, changed referenced function and imported module.
                changed=fn.replace('return "./"..name','return "./b"')
                clean(changed)
                assert 'onlyB' in hover(changed)
                clean(fn)
                c.open(a,'return {changed=true}')
                clean(fn+'\nlocal changed:boolean=result.changed')
                assert 'changed' in hover(fn)
                sentinel=root/'forbidden'
                for expression in [
                    'while true do end', 'return get(name)', 'local s="x" for i=1,32 do s=s..s end return s',
                    'return process.getenv("HOME")','return require("@xtx/ffi")',
                    'return require("@xtx/system/registry")','return http.fetch("https://example.invalid")',
                    'return process.exec("test")',f'fs.writeSync("{sentinel.as_posix()}","bad") return "./b"',
                    'return string.rep("x",1000000000)',
                ]:
                    body=fn.replace('return "./"..name',expression)
                    # Some snippets also have legitimate static diagnostics.
                    started=time.monotonic()
                    change(body)
                    info=hover(body)
                    assert 'any' in info,(expression,info)
                    assert time.monotonic()-started<3
                    assert not sentinel.exists()
                # Change the document while an earlier request may be in flight.
                for n in range(10):
                    version+=1
                    c.change(main,fn.replace('return "./"..name','while true do end')+'\n--'+str(n),version)
                    c.next_id+=1
                    c.send({'jsonrpc':'2.0','id':c.next_id,'method':'textDocument/diagnostic','params':doc})
                    time.sleep(0.001)
                clean(changed)
                assert 'onlyB' in hover(changed)
    print('Inference, dynamic imports, evaluation limits and edits passed')
if __name__=='__main__':main()
