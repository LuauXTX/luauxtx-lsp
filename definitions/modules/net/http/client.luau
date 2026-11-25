local Promise=require("@luauxtx/async/promise")
export type Response={status:number,ok:boolean,body:string,text:(self:Response)->string}
local http:{fetch:(url:string)->Promise.Promise<Response>}=nil::any
return http
