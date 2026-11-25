local Request=require("@luauxtx/net/http/request")
local Response=require("@luauxtx/net/http/response")
type Handler=(request:Request.Request,response:Response.Response)->()
export type Router={route:(self:Router,method:string,pattern:string,handler:Handler)->Router,get:(self:Router,pattern:string,handler:Handler)->Router,post:(self:Router,pattern:string,handler:Handler)->Router,put:(self:Router,pattern:string,handler:Handler)->Router,delete:(self:Router,pattern:string,handler:Handler)->Router,handle:(self:Router,request:Request.Request,response:Response.Response)->()}
local router:{new:()->Router}=nil::any
return router
