local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
export type Readable = {
    read:(self:Readable,length:number?)->XtxPromise<string?>,
    chunks:(self:Readable)->(()->string?),
    pipeTo:(self:Readable,target:Writable)->XtxPromise<()>,
    onData:(self:Readable,callback:(string)->...any)->XtxPromise<()>,
    cancel:(self:Readable)->XtxPromise<()>,close:(self:Readable)->XtxPromise<()>,
}
export type Writable = {
    write:(self:Writable,data:string|buffer)->XtxPromise<number>,
    cancel:(self:Writable)->XtxPromise<()>,close:(self:Writable)->XtxPromise<()>,
}
type Stream = {
    readable:(pull:(number)->(string|buffer|XtxPromise<string?>)?,close:(()->...any)?,chunkSize:number?)->Readable,
    writable:(push:(string)->...any,close:(()->...any)?)->Writable,
    transform:(source:Readable,convert:(string)->...any,finish:(()->...any)?)->Readable,
    reader:(handle:any,chunkSize:number?)->Readable,writer:(handle:any)->Writable,
}
local stream:Stream=nil::any
return stream
