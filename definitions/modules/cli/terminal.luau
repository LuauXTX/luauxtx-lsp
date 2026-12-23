local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
export type Capabilities={stdin:boolean,stdout:boolean,stderr:boolean,color:boolean}
local terminal:{
    write:(data:string)->(),writeError:(data:string)->(),flush:()->(),isTTY:()->boolean,
    capabilities:()->Capabilities,size:()->(number?,number?),moveTo:(x:number,y:number)->boolean,
    setCursorVisible:(visible:boolean)->boolean,clear:()->boolean,clearLine:()->boolean,
    style:(text:string,style:string)->string,onResize:(callback:(number,number)->())->XtxPromise<()>,
}=nil::any
return terminal
