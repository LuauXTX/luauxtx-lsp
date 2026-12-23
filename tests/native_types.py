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
--!native
local gfx=require("@luauxtx/gfx")
local clip:string?=gfx.getClipboardText()
if clip then gfx.setClipboardText(clip) end
local font=gfx.loadFont(nil,16)
local width:number=gfx.measureText("hello",font)
local content:string=fs.readSync("file")
local response=http.fetch("https://example.com"):await()
local status:number=response.status
local value:number=Promise.resolve(42):await()
local task=require("@luauxtx/async/task")
task.spawn(function(n:number) print(n) end,42)
local path=require("@xtx/system/path")
local reg=require("@xtx/system/registry")
local key:reg.Key=reg.create("HKCU","Software/Example",{view=64})
key:set("Version","1.0","string")
local namesOfKeys:{string}=key:keys()
key:close()
local sys=require("@xtx/system/os")
local folder:string=sys.knownFolder("LocalAppData")
local assets=require("@luauxtx/assets")
local bundled:boolean=assets.isBundled()
local assetInfo:assets.AssetStat=assets.stat("example")
local stored:number?=assetInfo.storedSize
local digest:string=assets.hash(assetInfo.path,"sha256")
local part:string=assets.readRange("example",0,assets.size("example"))
assets.extract("example",folder,{overwrite=false,onProgress=function(done,total)
    local left:number=total-done
end}):await()
local exists:boolean=assets.exists("example")
local digest:string=process.inspectRuntime("runtime.dll"):await().sha256
local elevated:boolean=process.isElevated()
local code:number?=process.elevate({executable=process.executable,args={"--ok"},wait=true}):await().code
local bundle=process.bundle
if bundle and bundle.isBundled() then
    local data:string=bundle.read("test")
    local meta:assets.AssetStat=bundle.stat("test")
    local bytes:string=bundle.readRange("test",0,bundle.size("test"))
    local hex:string=bundle.hash("test","sha256")
    bundle.extract("test",folder,{onProgress=function(written,total) print(written,total) end}):await()
end
local absolute:string=path.absolute("src/main.luau")
local rel:string=path.relative("src",absolute)
local files=require("@xtx/system/fs")
local wide=require("@luauxtx/serde/utf16")
local encoded:buffer=wide.encode("Hi",{endian="big",bom=true,nullTerminated=true})
local decoded:string=wide.decode(encoded,{bom=true,nullTerminated=true})
local entries:{files.DirEntry}=files.readDir(".",{metadata=true,followSymlinks=false}):await()
local names:{string}=fs.readDir("."):await()
local entryName:string=entries[1].name
local modified:number?=files.lstat("a"):await().modifiedAt
local link:boolean=fs.stat("a",{followSymlinks=false}):await().isSymlink
local real:string=files.realpath("."):await()
local safe:boolean=fs.checkPath(".",{recursive=true,rejectReparsePoints=true}):await()
files.write("path",encoded,{overwrite=false,atomic=true}):await()
files.rename("old","new",{overwrite=false}):catch(function(e:files.FileError) print(e.code) end)
local parts:{string}=path.parts(path.normalize(rel))
local json=require("@luauxtx/serde/json")
local obj=json.emptyObject()
obj.child=json.null
local formatted:string=json.pretty(obj)
local valid:boolean=json.object(json.decode(formatted,1024))
local array:boolean=json.isArray(json.decode("[]"))
local yaml=require("@xtx/serde/yaml")
local shared:boolean=yaml.null==json.null
local ffi=require("@xtx/ffi")
local canonical=require("@luauxtx/ffi")
local lib:ffi.Library=canonical.load("./example.dll")
local add=lib:bind("add",{args={"i32","i32"},returns="i32"})
local sum:number=add(10,20)
local memory:canonical.Memory=ffi.alloc(4)
local ptr:ffi.Pointer=ffi.offset(memory,1)
local view:ffi.Borrowed=ffi.borrow(ptr,3)
ffi.write(view,0,buffer.create(3))
memory:write(0,buffer.create(3))
local raw:string=ffi.read(view,0,3)
view:write(0,raw)
ffi.copy(memory,view,3)
view:release()
local osCode:number=ffi.lastError()
lib:bind("words",{args={"ptr","usize",{struct={"usize","isize"}}},returns="isize"})
lib:bind("transform",{args={{callback={args={"usize"},returns="isize"}}},returns="ptr"})
memory:write(0,"data")
local bytes:string=memory:read(0,4)
memory:free()
local record:ffi.Struct={struct={"u8","f64","i16"}}
local adjust=lib:bind("adjust",{args={record},returns=record,abi="c"})
lib:bind("visit",{args={"pointer",{callback={args={},returns="void",abi="system"}}},returns="u8"})
local twice=lib:bind("twice",{args={"i32",{callback={args={"i32"},returns="i32"}}},returns="i32"})
twice(3,function(n:number) return n*2 end)
local short=lib:bind("add","(i32, i32) -> i32")
local bulk=ffi.load("./example.dll", {add="(i32, i32) -> i32", twice="(i32, (i32) -> i32) -> i32", tiny={args={"i8"}, returns="i8"}})
@native
local function double(n:number):number return n*2 end
local result:number=bulk.add(short(10,20),bulk.twice(3,double))
bulk:bind("store","(pointer, u8) -> void")
local stream=require("@xtx/stream")
local source:stream.Readable=files.reader("data",128):await()
source:onData(function(chunk) print(#chunk) end)
local f:files.Handle=files.open("data","r"):await()
local offset:number=f:seek(0,"end"):await()
files.watch("src",{recursive=true}):onChange(function(change) print(change.kind) end)
local thread=require("@luauxtx/thread")
local pool:thread.Pool=thread.pool("./worker",2)
local aligned=ffi.alloc(32,16)
local layout:ffi.Layout=ffi.layout({array="u16",count=4})
ffi.writePointer(aligned,nil)
local child=process.start("echo",{"hello"})
child.stdout:onData(function(bytes) print(bytes) end)
local db=require("@xtx/database/sqlite").open():await()
local changed:number=db:execute("select ?",{42}):await()
db:transaction(function(tx) tx:execute("delete from items"):await() end):await()
local count:number=db:transaction(function(tx) return tx:execute("delete from items") end):await()
local line:string?=require("@xtx/cli/input").readLine():await()
local compressed= require("@xtx/compression")
local active:boolean=require("@xtx/modules").isLoaded("./worker")
local blob:stream.Readable=assets.reader("file.bin")
'''
            client.open(main,text)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            assert not [i for i in diagnostics['items'] if i.get('severity')==1],diagnostics
            invalid=['db:transaction(function(tx) tx:execute(false) end)','files.open("file","bad")','thread.pool("x","many")','process.start(false)','ffi.alloc(4,"bad")',
                     'thread.spawn(false)','source:read("huge")','assets.size(1)','assets.readRange("a",false,2)','assets.hash("example","bad")',
                     'assets.extract("test",folder,{onProgress=true})','local wrongSize:string=assets.stat("a").size',
                     'ffi.alloc("four")','memory:read(0,"four")','lib:bind("x",42)','ffi.load("example.dll",42)',
                     'ffi.read(123,0,1)','ffi.write(memory,0,true)','ffi.copy(memory,nil,0)','ffi.offset(view,false)',
                     'view:free()','memory:release()','gfx.setClipboardText(123)','local wrong:string=ffi.lastError()',
                     'wide.encode("X",{endian="invalid"})','wide.decode("bytes")','files.write("path",false)',
                     'fs.checkPath(".",{recursive="yes"})','files.rename("a","b",{overwrite=1})',
                     'path.absolute(false)','path.relative("src",42)','path.parts({})','json.decode("{}",false)',
                     'local bad:ffi.Bindings={add=42}',
                     'lib:bind("x",{args={"void"},returns="i32"})',
                     'lib:bind("x",{args={},returns="invalid"})','lib:bind("x",{args={},returns="void",abi="invalid"})',
                     'lib:bind("x",{args={{callback={args={"void"},returns="i32"}}},returns="void"})',
                     'lib:bind("x",{args={{callback={args={},returns="void",abi="bad"}}},returns="void"})']
            client.change(main,text+'\n'.join(invalid),2)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            errors={i['range']['start']['line'] for i in diagnostics['items'] if i.get('severity')==1}
            assert set(range(text.count('\n'),text.count('\n')+len(invalid))) <= errors,diagnostics
            print(f'{len(paths)} native declarations and native globals typechecked successfully')
if __name__=='__main__':main()
