local Promise=require("@luauxtx/async/promise")
local dns:{lookup:(host:string)->Promise.Promise<{string}>}=nil::any
return dns
