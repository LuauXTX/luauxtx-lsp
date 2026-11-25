export type Response={status:(self:Response,code:number)->Response,header:(self:Response,name:string,value:any)->Response,send:(self:Response,body:any)->Response,json:(self:Response,value:any)->Response,result:(self:Response)->(number,{[string]:string},string)}
local response:{new:()->Response}=nil::any
return response
