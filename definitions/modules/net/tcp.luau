local Promise=require("@luauxtx/async/promise")
export type Socket={send:(self:Socket,data:string)->Promise.Promise<nil>,receive:(self:Socket)->Promise.Promise<string?>}
local tcp:{connect:(host:string,port:number)->Promise.Promise<Socket>,listen:(port:number,handler:(socket:Socket,host:string,remotePort:number)->())->number}=nil::any
return tcp
