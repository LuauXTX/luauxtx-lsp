local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
local Streams = require("@xtx/stream")
type XtxReadable = Streams.Readable
-- Module declarations
export type Format="gzip"|"zstd"
local compression:{
    compress:(source:XtxReadable,format:Format)->XtxReadable,
    decompress:(source:XtxReadable,format:Format,maxBytes:number?)->XtxReadable,
    zip:{
        create:(archive:string,entries:{[string]:string})->XtxPromise<()>,
        extract:(archive:string,destination:string,maxBytes:number?)->XtxPromise<()>,
        reader:(archive:string,name:string,maxBytes:number?)->XtxReadable,
    },
}=nil::any
return compression
