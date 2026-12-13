import * as fs from 'node:fs';
import * as path from 'node:path';
export interface Tool { command: string; args: string[] }
// Only forward known flags. A workspace setting must never grant FFI access.
export function runArguments(file: string, nativeMode: string): string[] {
    if(nativeMode==='all')return ['--native-all',file];
    if(nativeMode==='off')return ['--no-native',file];
    return [file];
}
export function findExecutable(names: string[], env=process.env): string | undefined {
    for(const directory of (env.PATH ?? '').split(path.delimiter)) for(const name of names) {
        const candidate=path.join(directory.replace(/^"|"$/g,''),name);
        try { if(fs.statSync(candidate).isFile())return candidate; } catch { /* Continue PATH search. */ }
    }
    return undefined;
}
// Read launcher paths; never execute a shell to discover tools.
export function launcherTool(filename: string): Tool | undefined {
    try {
        if(fs.statSync(filename).size>32768)return undefined;
        const text=fs.readFileSync(filename,'utf8');
        for(const line of text.split(/\r?\n/)) {
            const match=line.match(/^\s*@?"([^"\r\n]+\.exe)"(?:\s+"([^"\r\n]+\.luau)")?(?:\s+%\*)?\s*$/i);
            if(match && path.isAbsolute(match[1]) && fs.existsSync(match[1]) && (!match[2]||fs.existsSync(match[2])))return {command:match[1],args:match[2]?[match[2]]:[]};
        }
    } catch { /* Not a supported generated launcher. */ }
    return undefined;
}
export function runtimeTool(setting='auto'): Tool | undefined {
    const found=setting==='auto'?findExecutable(process.platform==='win32'?['luauxtx.exe','LuauXTX.exe','luauxtx.cmd','LuauXTX.cmd']:['luauxtx','LuauXTX']):setting;
    if(!found)return undefined;
    if(/\.(cmd|bat)$/i.test(found))return launcherTool(found);
    return fs.existsSync(found)?{command:found,args:[]}:undefined;
}
export function packageTool(setting: string, runtime: Tool | undefined): Tool | undefined {
    const found=setting==='auto'?findExecutable(process.platform==='win32'?['xtpkg.exe','xtpkg.cmd']:['xtpkg']):setting;
    if(found) {
        if(/\.(cmd|bat)$/i.test(found)){ const tool=launcherTool(found);if(tool)return tool; }
        else if(found.endsWith('.luau')){ if(runtime)return {command:runtime.command,args:[...runtime.args,found]}; }
        else if(fs.existsSync(found))return {command:found,args:[]};
    }
    const home=process.platform==='win32'?process.env.LOCALAPPDATA:(process.env.XDG_DATA_HOME||path.join(process.env.HOME||'','.local/share'));
    const bootstrap=home&&path.join(home,'xtpkg/app/src/bootstrap.luau');
    if(setting==='auto'&&runtime&&bootstrap&&fs.existsSync(bootstrap))return {command:runtime.command,args:[...runtime.args,bootstrap]};
    return undefined;
}
