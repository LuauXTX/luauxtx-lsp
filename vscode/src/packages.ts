import * as fs from 'node:fs';
import * as path from 'node:path';
import * as os from 'node:os';
import {validName,validImport,validAlias,parseManifest} from './manifest';
export interface Package {name:string;entry:string;root:string;version?:string}
export function readBounded(filename:string,limit=2*1024*1024):string {
    const stat=fs.statSync(filename);if(!stat.isFile()||stat.size>limit)throw new Error('File is not regular or exceeds size limit');
    const descriptor=fs.openSync(filename,'r');
    try {const buffer=Buffer.alloc(limit+1);const size=fs.readSync(descriptor,buffer,0,buffer.length,0);if(size>limit)throw new Error('File exceeds size limit');return buffer.subarray(0,size).toString('utf8');}finally{fs.closeSync(descriptor);}
}
function mapPath(value:unknown):value is string {
    return typeof value==='string'&&value.length>0&&value.length<=1024&&value.split('/').every(part=>part!==''&&part!=='.'&&part!=='..'&&!/[ .]$/.test(part)&&/^[A-Za-z0-9_.+@ ()-]+$/.test(part)&&!/^(con|prn|aux|nul|com\d|lpt\d)$/i.test(part.split('.')[0]));
}
function within(filename:string,parent:string):boolean {
    const relative=path.relative(parent,filename);return relative!==''&&!relative.startsWith('..'+path.sep)&&relative!=='..'&&!path.isAbsolute(relative);
}
export function packagesFrom(directory:string):Package[] {
    const result:Package[]=[];const seen=new Set<string>();
    for(let current=path.resolve(directory),depth=0;depth<128;depth++) {
        const map=path.join(current,'packages/.xtpkg-imports.json');
        if(fs.existsSync(map)) {
            let records:Record<string,unknown>;
            try {const parsed:unknown=JSON.parse(readBounded(map));if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))break;records=parsed as Record<string,unknown>;}catch{break;}
            for(const [name,raw]of Object.entries(records)) {
                if(seen.has(name))continue;seen.add(name);
                try {
                    if(!validImport(name)||!raw||typeof raw!=='object')continue;
                    const record=raw as Record<string,unknown>;const relative=typeof record.path==='string'?record.path.replace(/^\.\//,''):record.path;
                    if(!mapPath(relative)||!mapPath(record.entry)||!record.entry.match(/\.luau?$/))continue;
                    const packages=fs.realpathSync(path.join(current,'packages'));const root=fs.realpathSync(path.join(packages,relative));
                    const entry=fs.realpathSync(path.join(root,record.entry));
                    if(!within(root,packages)||!within(entry,root)||!fs.statSync(root).isDirectory()||!fs.statSync(entry).isFile())continue;
                    result.push({name,entry,root,version:typeof record.version==='string'?record.version:undefined});
                }catch{/* Bad nearest records block ancestor fallback for the same name. */}
            }
        }
        const parent=path.dirname(current);if(parent===current)break;current=parent;
    }
    return result;
}
export function owningProject(filename:string,boundary?:string):string {
    for(let current=path.dirname(filename),depth=0;depth<128;depth++) {
        if(fs.existsSync(path.join(current,'xtpkg.toml')))return current;
        if(current===boundary)break;const parent=path.dirname(current);if(parent===current)break;current=parent;
    }
    return boundary??path.dirname(filename);
}
export function cachedPackageNames(directory:string):string[] {
    const names=new Set(packagesFrom(directory).map(p=>p.name));
    const official='https://raw.githubusercontent.com/LuauXTX/xtpkg-registry/main';
    const mappings=new Map<string,string>([['official',official]]);
    let registry=official;
    const base=(value:string)=>value.replace(/\\/g,'/').replace(/\/+$/,'').replace(/^https:\/\/[^/]+/i,host=>host.toLowerCase().replace(/:443$/,''));
    const addMappings=(entries:unknown)=>{
        if(entries&&typeof entries==='object')for(const [name,value] of Object.entries(entries).slice(0,256)){
            if(typeof value==='string'&&name!=='official'&&validAlias(name))mappings.set(name,base(value));
        }
    };
    const home=process.env.XTPKG_CONFIG_HOME??process.env.APPDATA??process.env.XDG_CONFIG_HOME??path.join(os.homedir(),'.config');
    try {
        const config=JSON.parse(readBounded(path.join(home,'xtpkg/config.json'),65536));
        addMappings(config.registries);
        if(typeof config.registry==='string')registry=config.registry;
    }catch{/* No saved registries. */}
    registry=process.env.XTPKG_REGISTRY??registry;
    try {
        const project=parseManifest(readBounded(path.join(directory,'xtpkg.toml'),1024*1024)).sections.registries;
        addMappings(project);
        if(typeof project?.default==='string')registry=project.default;
    }catch{/* No project aliases. */}
    const indexes=new Map<string,string[]>();
    for(const [alias,url] of [['',base(registry)],...mappings]){
        for(const key of [url+'\n/index.json',url+'/index.json']){
            const prefixes=indexes.get(key)??[];
            prefixes.push(alias?alias+':':'');
            indexes.set(key,prefixes);
        }
    }
    if(registry===process.env.XTPKG_REGISTRY&&!registry.includes('://'))try {
        const index=JSON.parse(readBounded(path.join(registry,'index.json')));
        for(const name of Object.keys(index.packages??{}).slice(0,10000))if(validName(name))names.add(name);
    }catch{/* No local registry index. Network access is never attempted. */}
    const cache=process.env.XTPKG_CACHE_DIR??(process.platform==='win32'?path.join(process.env.LOCALAPPDATA??os.homedir(),'xtpkg/cache'):path.join(process.env.XDG_CACHE_HOME??path.join(os.homedir(),'.cache'),'xtpkg'));
    // A bounded scan of existing XTPKG metadata; never refresh/download it.
    try {
        let budget=8*1024*1024;
        for(const file of fs.readdirSync(path.join(cache,'metadata')).filter(name=>/^[a-f0-9]{64}\.json$/.test(name)).slice(0,256)) {
            try {
                const text=readBounded(path.join(cache,'metadata',file),Math.min(budget,1024*1024));budget-=Buffer.byteLength(text);
                const {key,data}=JSON.parse(text);
                const prefixes=indexes.get(key);
                if(prefixes&&data?.packages&&typeof data.packages==='object') {
                    for(const name of Object.keys(data.packages).slice(0,10000)) {
                        if(!validName(name))continue;
                        for(const prefix of prefixes)names.add(prefix+name);
                        if(names.size>=10000)break;
                    }
                }
            }catch{/* Corrupt cache metadata is never executable or authoritative. */}
            if(budget<=0)break;
        }
    }catch{/* No metadata cache yet. */}
    return [...names].sort();
}
