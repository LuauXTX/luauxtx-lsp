local Async = require("@xtx/async/promise")
type XtxPromise<T...> = Async.Promise<T...>
-- Module declarations
export type Scalar=string|number|boolean|buffer|XtxSqlNull
export type Row={[string]:Scalar}
export type Cursor={next:(self:Cursor)->XtxPromise<Row?>,close:(self:Cursor)->XtxPromise<()>}
export type Statement={
    execute:(self:Statement,params:{Scalar}?)->XtxPromise<number>,query:(self:Statement,params:{Scalar}?)->XtxPromise<{Row}>,
    rows:(self:Statement,params:{Scalar}?)->Cursor,close:(self:Statement)->XtxPromise<number>,
}
export type Session={
    execute:(self:Session,sql:string,params:{Scalar}?)->XtxPromise<number>,
    query:(self:Session,sql:string,params:{Scalar}?)->XtxPromise<{Row}>,
    rows:(self:Session,sql:string,params:{Scalar}?)->Cursor,prepare:(self:Session,sql:string)->XtxPromise<Statement>,
}
export type Database=Session & {
    close:(self:Database)->XtxPromise<()>,transaction: <T>(self:Database,callback:((Session)->(XtxPromise<T>|T)) | ((Session)->()))->XtxPromise<T>,
}
local sqlite:{null:XtxSqlNull,open:(path:string?)->XtxPromise<Database>}=nil::any
return sqlite
