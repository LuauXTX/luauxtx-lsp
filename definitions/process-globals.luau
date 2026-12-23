-- Authoritative globals: LuauXTX src/native.rs at the revision in dependencies.json.
type XtxProcessOptions = {cwd: string?, env: {[string]: string}?}
type XtxBundle = {
    entrypoint:string, metadata:{[string]:string}, profile:string, jit:string, shared:boolean,
    exists:(name:string)->boolean, read:(name:string)->string, list:()->{string},
    isBundled:()->boolean, size:(name:string)->number,
    stat:(name:string)->{path:string,size:number,storedSize:number?,compressed:boolean},
    hash:(name:string,algorithm:"sha224"|"sha256"|"sha384"|"sha512")->string,
    reader:(name:string,chunkSize:number?)->XtxReadable,
    readRange:(name:string,offset:number,length:number)->string,
    extract:(name:string,outputPath:string,options:{overwrite:boolean?,sha256:string?,onProgress:((bytesWritten:number,totalBytes:number)->())?}?)->XtxPromise<()>,
}
type XtxExit={code:number,timedOut:boolean,terminated:boolean}
type XtxChild={
    pid:number,stdin:XtxWritable,stdout:XtxReadable,stderr:XtxReadable,
    wait:(self:XtxChild)->XtxPromise<XtxExit>,terminate:(self:XtxChild)->XtxPromise<XtxExit>,
    cancel:(self:XtxChild)->XtxPromise<XtxExit>,onExit:(self:XtxChild,callback:(XtxExit)->...any)->XtxPromise<any>,
}
type XtxProcess = {
    start:(command:string,args:{string}?,options:{cwd:string?,env:{[string]:string}?,timeoutMs:number?,clearEnv:boolean?}?)->XtxChild,
    executable:string, executableDir:string, bundle:XtxBundle?, readLine:()->string?,
    inspectRuntime:(path:string)->XtxPromise<{size:number,sha256:string,version:string?,compatible:boolean,reason:string?,isPE:boolean,abiVersion:number?}>,
    isElevated:()->boolean,
    elevate:(options:{executable:string,args:{string}?,wait:boolean?})->XtxPromise<{pid:number,code:number?}>,
    argv: {string}, cwd: () -> string, getenv: (name: string) -> string?,
    chdir: (path: string) -> (), exit: (code: number?) -> never,
    spawn: (command: string, arguments: {string}?, options: XtxProcessOptions?) -> number,
    exec: (command: string, arguments: {string}?, options: XtxProcessOptions?) -> {code: number, stdout: string, stderr: string},
}
declare process: XtxProcess
