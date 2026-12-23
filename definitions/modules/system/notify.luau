local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
local notify:{supported:()->boolean,show:(title:string,description:string?,icon:string?)->XtxPromise<()>}=nil::any
return notify
