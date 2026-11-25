local Promise=require("@luauxtx/async/promise")
export type Message={type:string,data:string}
export type Socket={send:(self:Socket,message:any)->Promise.Promise<nil>,sendBinary:(self:Socket,bytes:string)->Promise.Promise<nil>,receive:(self:Socket)->Promise.Promise<Message?>,close:(self:Socket)->Promise.Promise<nil>}
local websocket:{connect:(url:string)->Promise.Promise<Socket>,listen:(port:number,handler:(socket:Socket)->())->number}=nil::any
return websocket
