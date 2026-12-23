local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
local Streams = require("@xtx/stream")
type XtxReadable = Streams.Readable
type XtxWritable = Streams.Writable
-- Module declarations
export type Connection={
    reader:XtxReadable,writer:XtxWritable,send:(self:Connection,message:any)->XtxPromise<number>,
    receive:(self:Connection)->XtxPromise<any>,onClose:(self:Connection,callback:()->())->XtxPromise<()>,
    close:(self:Connection)->XtxPromise<()>,cancel:(self:Connection)->XtxPromise<()>,
}
export type Server={
    accept:(self:Server)->XtxPromise<Connection>,close:(self:Server)->XtxPromise<()>,
    onConnection:(self:Server,callback:(Connection)->())->XtxPromise<()>,
}
local ipc:{listen:(name:string)->Server,connect:(name:string)->XtxPromise<Connection>}=nil::any
return ipc
