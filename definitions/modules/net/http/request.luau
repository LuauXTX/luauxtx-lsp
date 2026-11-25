export type Request={method:string,path:string,url:string,query:string,headers:{[string]:string},body:string,params:{[string]:string}?}
local request:{new:(method:string,target:string,headers:{[string]:string}?,body:string?)->Request}=nil::any
return request
