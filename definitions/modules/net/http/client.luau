local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
local Streams = require("@xtx/stream")
type XtxReadable = Streams.Readable
-- Module declarations
export type Options = {
    method:string?,headers:{[string]:string}?,body:(string|buffer|XtxReadable)?,
    timeoutMs:number?,connectTimeoutMs:number?,maxBytes:number?,chunkSize:number?,
    onDownload:((number,number?)->())?,onUpload:((number,number?)->())?,
}
export type Response={status:number,ok:boolean,body:string,contentLength:number?,text:(self:Response)->string}
export type StreamingResponse={status:number,ok:boolean,contentLength:number?,stream:XtxReadable}
type Client={
    fetch:(url:string,options:Options?)->XtxPromise<Response>,
    stream:(url:string,options:Options?)->XtxPromise<StreamingResponse>,
}
local http:Client=nil::any
return http
