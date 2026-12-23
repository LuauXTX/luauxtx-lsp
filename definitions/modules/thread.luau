local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
export type Worker={
    send:(self:Worker,value:any)->(),receive:(self:Worker)->XtxPromise<any>,
    close:(self:Worker)->(),cancel:(self:Worker)->(),join:(self:Worker)->XtxPromise<()>,
}
export type Pool={
    run:(self:Pool,value:any)->XtxPromise<any>,close:(self:Pool)->XtxPromise<()>,cancel:(self:Pool)->(),
}
local thread:{
    cores:()->number,isWorker:()->boolean,cancelled:()->boolean,
    send:(value:any)->(),receive:()->XtxPromise<any>,
    spawn:(path:string)->Worker,pool:(path:string,count:number?)->Pool,
}=nil::any
return thread
