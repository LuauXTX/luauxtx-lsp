local Request=require("@luauxtx/net/http/request")
local Response=require("@luauxtx/net/http/response")
local Router=require("@luauxtx/net/http/router")
export type Server={listen:(self:Server,port:number)->number}
local http:{createServer:(handler:((Request.Request,Response.Response)->())|Router.Router)->Server}=nil::any
return http
