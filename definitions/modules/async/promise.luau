export type Promise<T...> = {
    cancel:(self:Promise<T...>)->boolean,
    await: (self:Promise<T...>)->T...,
    andThen: <U...>(self:Promise<T...>,fulfilled:((T...)->U...)?,rejected:((any)->U...)?)->Promise<U...>,
    catch: <U...>(self:Promise<T...>,rejected:(any)->U...)->Promise<U...>,
}
type Constructor = {
    run:<A...,R...>(callback:(A...)->R...,A...)->Promise<R...>,
    cancellable:<A...,R...>(callback:(A...)->R...,A...)->Promise<R...>,
    new:<T...>(executor:(resolve:(T...)->(),reject:(any)->())->())->Promise<T...>,
    resolve:<T...>(T...)->Promise<T...>,reject:(reason:any)->Promise<never>,
    all:<T>(values:{T|Promise<T>})->Promise<{T}>,
}
local Promise:Constructor=nil::any
return Promise
