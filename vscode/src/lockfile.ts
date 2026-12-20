// Read XTPKG's format-2 and format-3 scalar TOML/JSON encoding for display and staleness.
// This is not an installer/integrity verifier; import maps alone select modules.
import {validName,validImport} from './manifest';
export interface LockedPackage {name:string;version:string;source:string;revision:string;entry:string}
export interface Lock {references?:Record<string,string>;roots:Record<string,string>;packages:Record<string,LockedPackage>}
function record(value:unknown):value is Record<string,unknown>{return !!value&&typeof value==='object'&&!Array.isArray(value);}
export function parseLock(text:string):Lock {
    if(Buffer.byteLength(text)>4*1024*1024)throw new Error('Lockfile exceeds 4 MiB');
    const header:Record<string,unknown>={};const packages:Record<string,Record<string,unknown>>=Object.create(null);let current=header;
    for(const line of text.split(/\r?\n/)) {
        if(/^\s*(#.*)?$/.test(line))continue;
        const table=/^\[packages\.(".*")\]$/.exec(line);
        if(table){const name:unknown=JSON.parse(table[1]);if(typeof name!=='string'||!validName(name.replace(/^[0-9a-f]{64}:/,''))||Object.hasOwn(packages,name))throw new Error('Invalid/duplicate locked package');current=packages[name]=Object.create(null);continue;}
        const field=/^(\w+)\s*=\s*(.+)$/.exec(line);if(!field||Object.hasOwn(current,field[1]))throw new Error('Malformed/duplicate lockfile field');
        const allowed=current===header?['lock_version','roots','registries','defaultRegistry','references']:['name','version','source','revision','integrity','entry','registry','external','localSource','requirements','dependencies','registries','references'];
        if(!allowed.includes(field[1]))throw new Error('Unknown lockfile field');
        let value:unknown=JSON.parse(field[2]);
        if(['roots','requirements','dependencies','references','registries'].includes(field[1])){if(typeof value!=='string')throw new Error('Invalid locked dependency map');value=JSON.parse(value);if(!record(value))throw new Error('Invalid locked dependency map');}
        current[field[1]]=value;
    }
    const multi=header.lock_version===3;
    if((header.lock_version!==2&&!multi)||!record(header.roots)||Object.keys(packages).length>256)throw new Error('Unsupported or malformed lockfile');
    if(multi&&(!record(header.references)||!record(header.registries)||typeof header.defaultRegistry!=='string'))throw new Error('Missing locked registry bindings');
    const references=multi?header.references as Record<string,string>:undefined;
    for(const [name,spec]of Object.entries(header.roots)) {
        const id=references?references[name]:name;
        if(!validImport(name)||typeof spec!=='string'||typeof id!=='string'||!packages[id]||packages[id].name!==name.split(':').at(-1))throw new Error('Invalid locked root');
    }
    for(const [name,value]of Object.entries(packages)) {
        if(value.name!==(multi?name.replace(/^[0-9a-f]{64}:/,''):name)||(multi&&!record(value.references))||!['version','source','revision','integrity','entry'].every(key=>typeof value[key]==='string')||!record(value.dependencies)||!record(value.requirements))throw new Error('Malformed locked package');
    }
    return {references,roots:header.roots as Record<string,string>,packages:packages as unknown as Record<string,LockedPackage>};
}
