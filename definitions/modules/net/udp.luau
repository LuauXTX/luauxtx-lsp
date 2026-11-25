local Promise=require("@luauxtx/async/promise")
export type Datagram={data:string,host:string,port:number}
export type Socket={port:number,send:(self:Socket,data:string,host:string,port:number)->Promise.Promise<number>,receive:(self:Socket)->Promise.Promise<Datagram>}
local udp:{bind:(port:number?,host:string?)->Socket}=nil::any
return udp
