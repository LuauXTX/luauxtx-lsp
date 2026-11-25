// Read XTPKG's format-2 scalar TOML/JSON encoding for display and staleness.
// This is not an installer/integrity verifier; import maps alone select modules.
import {validName} from './manifest';
export interface LockedPackage {name:string;version:string;source:string;revision:string;entry:string}
export interface Lock {roots:Record<string,string>;packages:Record<string,LockedPackage>}
function record(value:unknown):value is Record<string,unknown>{return !!value&&typeof value==='object'&&!Array.isArray(value);}
export function parseLock(text:string):Lock {
    if(Buffer.byteLength(text)>4*1024*1024)throw new Error('Lockfile exceeds 4 MiB');
    const header:Record<string,unknown>={};const packages:Record<string,Record<string,unknown>>=Object.create(null);let current=header;
    for(const line of text.split(/\r?\n/)) {
        if(/^\s*(#.*)?$/.test(line))continue;
        const table=/^\[packages\.(".*")\]$/.exec(line);
        if(table){const name:unknown=JSON.parse(table[1]);if(typeof name!=='string'||!validName(name)||Object.hasOwn(packages,name))throw new Error('Invalid/duplicate locked package');current=packages[name]=Object.create(null);continue;}
        const field=/^(\w+)\s*=\s*(.+)$/.exec(line);if(!field||Object.hasOwn(current,field[1]))throw new Error('Malformed/duplicate lockfile field');
        const allowed=current===header?['lock_version','roots']:['name','version','source','revision','integrity','entry','registry','external','localSource','requirements','dependencies'];
        if(!allowed.includes(field[1]))throw new Error('Unknown lockfile field');
        let value:unknown=JSON.parse(field[2]);
        if(['roots','requirements','dependencies'].includes(field[1])){if(typeof value!=='string')throw new Error('Invalid locked dependency map');value=JSON.parse(value);if(!record(value))throw new Error('Invalid locked dependency map');}
        current[field[1]]=value;
    }
    if(header.lock_version!==2||!record(header.roots)||Object.keys(packages).length>256)throw new Error('Unsupported or malformed lockfile');
    for(const [name,spec]of Object.entries(header.roots))if(!validName(name)||typeof spec!=='string'||!packages[name])throw new Error('Invalid locked root');
    for(const [name,value]of Object.entries(packages)) {
        if(value.name!==name||!['version','source','revision','integrity','entry'].every(key=>typeof value[key]==='string')||!record(value.dependencies)||!record(value.requirements))throw new Error('Malformed locked package');
    }
    return {roots:header.roots as Record<string,string>,packages:packages as unknown as Record<string,LockedPackage>};
}
