local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
export type Key={name:string,text:string?,ctrl:boolean,alt:boolean,shift:boolean}
local input:{
    isTTY:()->boolean,readLine:(prompt:string?)->XtxPromise<string?>,
    readPassword:(prompt:string?)->XtxPromise<string?>,readAll:()->XtxPromise<string>,readKey:()->XtxPromise<Key>,
}=nil::any
return input
