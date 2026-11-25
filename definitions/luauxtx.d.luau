-- Authoritative globals: LuauXTX src/native.rs at the revision in dependencies.json.
type XtxProcessOptions = {cwd: string?, env: {[string]: string}?}
type XtxProcess = {
    argv: {string}, cwd: () -> string, getenv: (name: string) -> string?,
    chdir: (path: string) -> (), exit: (code: number?) -> never,
    spawn: (command: string, arguments: {string}?, options: XtxProcessOptions?) -> number,
    exec: (command: string, arguments: {string}?, options: XtxProcessOptions?) -> {code: number, stdout: string, stderr: string},
}
declare process: XtxProcess
