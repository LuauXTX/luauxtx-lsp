/** XTPKG's scalar TOML dialect, ported from xtpkg/src/package/Toml.luau.
 * This parser is for manifests, never for Luau semantic analysis. */
export interface Issue {line:number;start:number;end:number;message:string}
type Value=string|number|boolean|string[];
export interface Declaration {section:string;key:string;value:Value;line:number;start:number;end:number}
export interface Manifest {sections:Record<string,Record<string,Value>>;declarations:Declaration[];issues:Issue[]}
export const buildKeys:Record<string,string[]>={
    build:['entrypoint','output','profile','mode','target','jit','strip','compress','include','exclude','installed_runtime'],
    'build.metadata':['name','version','description','icon'],
    'build.windows':['subsystem','executionLevel','icon','productName','companyName','fileVersion','productVersion','description'],
};
export const buildChoices:Record<string,string[]>={mode:['standalone','shared'],profile:['release','debug'],jit:['directives','off','all'],
    subsystem:['console','windows'],executionLevel:['asInvoker','highestAvailable','requireAdministrator']};
const supported=new Set(['package','dependencies','registries','scripts','bin',...Object.keys(buildKeys)]);
function globs(input:string):string[] {
    const values:string[]=[];
    const item=/\s*("(?:[^"\\]|\\.)*"|'[^']*')\s*(,|$)/y;
    if(!input.startsWith('[')||!input.endsWith(']'))throw new Error('Expected an array of quoted project globs');
    input=input.slice(1,-1).trim();
    while(item.lastIndex<input.length){
        const match=item.exec(input);
        if(!match)throw new Error('Invalid build glob array');
        values.push(String(scalar(match[1])));
    }
    return values;
}
export function validName(value:string):boolean {
    if(value.length>120)return false;
    const parts=value.split('/');return parts.length<=2&&parts.every(part=>part.length>0&&part.length<=60&&/^[a-z0-9][a-z0-9_-]*$/.test(part)&&!isReserved(part));
}
export function validAlias(value:string):boolean {
    return validName(value)&&!value.includes('/')&&!['git','path','file','http','https','default'].includes(value);
}
export function validImport(value:string):boolean {
    const parts=value.split(':');
    return parts.length===1?validName(value):parts.length===2&&validAlias(parts[0])&&validName(parts[1]);
}
function isReserved(value:string){return /^(con|prn|aux|nul|com\d|lpt\d)$/i.test(value.split('.')[0]);}
export function safeRelative(value:string):boolean {
    return value.length>0&&value.length<=240&&value.split('/').every(part=>part!==''&&part!=='.'&&part!=='..'&&!/[ .]$/.test(part)&&/^[A-Za-z0-9_.+@ ()-]+$/.test(part)&&!isReserved(part));
}
function uncomment(line:string):string {
    let quote='',escaped=false;
    for(let i=0;i<line.length;i++) {
        const c=line[i];
        if(quote){if(quote==='"'&&c==='\\'&&!escaped)escaped=true;else if(c===quote&&!escaped)quote='';else escaped=false;}
        else if(c==='"'||c==="'")quote=c;else if(c==='#')return line.slice(0,i);
    }
    return line;
}
function scalar(value:string):string|number|boolean {
    if(value[0]==='"'){const parsed:unknown=JSON.parse(value);if(typeof parsed==='string')return parsed;}
    else if(value[0]==="'"&&value.endsWith("'")&&!value.slice(1,-1).includes("'"))return value.slice(1,-1);
    else if(value==='true'||value==='false')return value==='true';
    else if(/^-?\d+$/.test(value))return Number(value);
    throw new Error('Use a single-line quoted string, boolean or integer. XTPKG does not accept arrays/inline tables here.');
}
export function parseManifest(text:string):Manifest {
    const result:Manifest={sections:Object.create(null),declarations:[],issues:[]};let section:string|undefined;const seen=new Set<string>();
    if(Buffer.byteLength(text)>1024*1024){result.issues.push({line:0,start:0,end:1,message:'xtpkg.toml exceeds 1 MiB'});return result;}
    const lines=text.split(/\r?\n/);
    for(let index=0;index<lines.length;index++) {
        const number=index,raw=lines[number];
        const line=uncomment(raw).trim();if(!line)continue;
        const issue=(message:string)=>result.issues.push({line:number,start:0,end:raw.length,message});
        if(line.startsWith('[')) {
            const header=/^\[([\w_.-]+)\]$/.exec(line);if(!header){issue('Unsupported or malformed TOML table header');section=undefined;continue;}
            section=header[1];if(seen.has(section))issue(`Duplicate TOML table: ${section}`);seen.add(section);
            if(supported.has(section))result.sections[section]??=Object.create(null);continue;
        }
        if(!section){issue('Manifest values must be inside a table');continue;}
        if(!supported.has(section))continue;
        const match=/^("[^"\r\n]+"|'[^'\r\n]+'|[\w_-]+)\s*=\s*(.+)$/.exec(line);
        if(!match){issue('Malformed TOML declaration');continue;}
        try {
            const key=match[1].startsWith('"')||match[1].startsWith("'")?String(scalar(match[1])):match[1];
            let input=match[2].trim();
            const array=section==='build'&&(key==='include'||key==='exclude');
            if(array && input.startsWith('[') && !input.endsWith(']')){
                const parts=[input];
                while(index+1<lines.length && !parts.at(-1)?.endsWith(']')){
                    if(/^\s*\[[\w.-]+\]/.test(lines[index+1]))break;
                    parts.push(uncomment(lines[++index]).trim());
                }
                input=parts.join(' ');
            }
            const value=array?globs(input):scalar(input);
            if(Object.hasOwn(result.sections[section],key)){issue(`Duplicate TOML key: ${key}`);continue;}
            result.sections[section][key]=value;const start=raw.indexOf(match[1]);
            result.declarations.push({section,key,value,line:number,start,end:start+match[1].length});
        }catch(error){issue(String(error));}
    }
    return result;
}
function semver(value:string):boolean {
    if(value.length>256)return false;
    const match=/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]+))?$/.exec(value);
    return !!match&&(!match[4]||match[4].split('.').every(p=>p!==''&&(!/^\d+$/.test(p)||p==='0'||!p.startsWith('0'))))&&(!match[5]||match[5].split('.').every(p=>p!==''));
}
export function validRange(value:string):boolean {
    if(!value||value.length>512)return false;
    return value.trim().split(/\s+/).every(token=>{
        if(['*','x','X'].includes(token))return true;
        const wildcard=/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.[xX*]$/.test(token);if(wildcard)return true;
        const match=/^(\^|~|>=|<=|>|<|=)?(.+)$/.exec(token);return !!match&&semver(match[2]);
    });
}
export function validSpec(value:string):boolean {
    if(!value||value.length>2048||/[\x00-\x1f\x7f]/.test(value))return false;
    if(value.startsWith('path:'))return value.length>5;
    const portable=value.replace(/\\/g,'/');
    if(portable.startsWith('./')||portable.startsWith('../')||portable.startsWith('/')||/^[A-Za-z]:\//.test(portable))return true;
    if(value.startsWith('git+')){const match=/^git\+(https:\/\/.+)#([0-9a-f]{40})$/.exec(value);return !!match&&validRepository(match[1]);}
    return validRange(value);
}
function validRepository(value:string):boolean {
    return value.length<=2048&&!/[\s\x00-\x1f@?#\\]/.test(value)&&/^https:\/\/[\w.-]+\/[\w._~/-]+$/.test(value);
}
export function validateManifest(parsed:Manifest):Issue[] {
    const issues=[...parsed.issues];const packageSection=parsed.sections.package;
    const error=(section:string,key:string,message:string)=>{
        const declaration=parsed.declarations.find(d=>d.section===section&&d.key===key);
        issues.push({line:declaration?.line??0,start:declaration?.start??0,end:declaration?.end??1,message});
    };
    for(const {section,key,value} of parsed.declarations){
        if(!Object.hasOwn(buildKeys,section))continue;
        if(section!=='build.metadata'&&!buildKeys[section].includes(key)){error(section,key,'Unknown build option');continue;}
        if(section==='build'&&['include','exclude'].includes(key))continue;
        if(section==='build'&&['strip','compress','installed_runtime'].includes(key)){
            if(typeof value!=='boolean')error(section,key,'Expected a boolean');
            continue;
        }
        if(typeof value!=='string'){error(section,key,'Expected a string');continue;}
        if(section==='build.metadata')continue;
        if(Object.hasOwn(buildChoices,key)&&!buildChoices[key].includes(value))error(section,key,'Expected '+buildChoices[key].join(' or '));
        if(['fileVersion','productVersion'].includes(key)&&(!/^\d+(\.\d+){0,3}$/.test(value)||value.split('.').some(s=>Number(s)>65535)))
            error(section,key,'Use up to four version numbers between 0 and 65535');
    }
    if(!packageSection&&!parsed.sections.build)issues.push({line:0,start:0,end:1,message:'Missing [package] table'});
    if(packageSection){
    if(typeof packageSection.name!=='string'||!validName(packageSection.name))error('package','name','Invalid package.name (expected lowercase name or scope/name)');
    if(typeof packageSection.version!=='string'||!semver(packageSection.version))error('package','version','package.version must be an exact SemVer 2.0 version');
    if(typeof packageSection.entry!=='string'||!safeRelative(packageSection.entry)||!/.+\.lua(u)?$/.test(packageSection.entry))error('package','entry','package.entry must be a safe relative .lua/.luau file');
    for(const key of ['native','capabilities'])if(key in packageSection)error('package',key,'Native capabilities are not supported by this XTPKG version');
    for(const key of ['description','license','repository']) {
        const value=packageSection[key];if(value!==undefined&&(typeof value!=='string'||!value||value.length>4096))error('package',key,`package.${key} must be a non-empty string`);
    }
    if(typeof packageSection.repository==='string'&&!validRepository(packageSection.repository))error('package','repository','Use a credential-free HTTPS repository URL');
    }
    for(const section of ['dependencies','registries','scripts','bin']) {
        const values=parsed.sections[section]??{};const limit=section==='bin'?64:256;
        if(Object.keys(values).length>limit)error(section,'',`Too many ${section} declarations (limit ${limit})`);
        for(const [key,value]of Object.entries(values)) {
            if(typeof value!=='string'||!value){error(section,key,'Expected a non-empty string');continue;}
            if(section==='registries'&&((key!=='default'&&!validAlias(key))||!(/^(?:https:\/\/[\w.-]+(?::\d+)?(?:\/[\w._~/-]*)?|[a-z]:[\\/].*|\/[^/].*)$/i.test(value))))error(section,key,'Expected a registry alias and HTTPS URL or absolute directory');
            if(section==='dependencies'&&(!validImport(key)||!(key.includes(':')?validRange(value):validSpec(value))))error(section,key,'Invalid dependency name/specification; use supported ranges, paths, or exact HTTPS Git commits');
            if(section==='bin'&&(!validName(key)||key.includes('/')||!safeRelative(value)||!/.+\.lua(u)?$/.test(value)))error(section,key,'Executable needs a portable unscoped name and safe relative .lua/.luau entry');
        }
    }
    return issues;
}
export const manifestDocs:Record<string,string>={
    build:'Options for luauxtx build.', 'build.windows':'Windows executable settings.', 'build.metadata':'Custom string metadata in process.bundle.',
    mode:'Use standalone or shared runtime packaging.',profile:'Use release or debug bytecode.',entrypoint:'Project-relative Luau entrypoint.',
    output:'Executable output path.',subsystem:'Choose windows for a GUI app or console for a terminal app.',
    executionLevel:'Windows manifest permission level. Defaults to asInvoker.',include:'Add assets or extra modules by project-relative glob.',
    exclude:'Skip files matching these project-relative globs.',installed_runtime:'Use a registered Windows runtime without copying the DLL.',
    jit:'Select directives, all or off.',icon:'Windows ICO file.',compress:'Compress bundle contents.',strip:'Remove bytecode debug information.',
    fileVersion:'Windows file version. Each component must fit in 16 bits.',productVersion:'Version of the Windows product.',
    companyName:'Publisher name in the version resource.',productName:'Product name in the version resource.',
    package:'Package identity and entrypoint.',registries:'Project registry aliases and their HTTPS URLs or local absolute directories.',dependencies:'Package names mapped to version ranges or explicit source specifications.',scripts:'Commands run only by an explicit xtpkg run action.',bin:'Executable names mapped to relative Luau entrypoints.',
    name:'Lowercase name or scope/name, with digits, hyphens and underscores.',version:'Exact semantic version, e.g. 1.2.3.',entry:'Safe relative .lua/.luau module entrypoint.',description:'Non-empty package description.',license:'Package license identifier.',repository:'Credential-free HTTPS source repository.',
};
