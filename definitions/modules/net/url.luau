export type URL={href:string,protocol:string,scheme:string,host:string,hostname:string,port:number?,pathname:string,search:string,hash:string}
export type Parts={scheme:string?,protocol:string?,host:string?,hostname:string?,port:number?,pathname:string?,search:string?,hash:string?}
local url:{encode:(value:any)->string,decode:(value:any)->string,parse:(value:any)->(URL?,string?),format:(parts:Parts)->string,resolve:(base:string,relative:string)->(string?,string?)}=nil::any
return url
