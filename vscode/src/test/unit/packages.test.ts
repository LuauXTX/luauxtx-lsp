import {test} from 'node:test';
import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import {packagesFrom,owningProject,cachedPackageNames} from '../../packages';
test('nested package scopes, entrypoints, and nearest invalid shadow',()=>{
    const root=fs.mkdtempSync(path.join(os.tmpdir(),'xtx-extension-'));
    try {
        fs.mkdirSync(path.join(root,'packages/scope/pkg'),{recursive:true});fs.writeFileSync(path.join(root,'packages/scope/pkg/init.luau'),'return {}');
        fs.writeFileSync(path.join(root,'packages/.xtpkg-imports.json'),JSON.stringify({'scope/pkg':{path:'./scope/pkg',entry:'init.luau',version:'1.0.0'}}));
        fs.mkdirSync(path.join(root,'src'));assert.equal(packagesFrom(path.join(root,'src'))[0].name,'scope/pkg');
        fs.mkdirSync(path.join(root,'src/packages'));fs.writeFileSync(path.join(root,'src/packages/.xtpkg-imports.json'),JSON.stringify({'scope/pkg':{path:'../escape',entry:'init.luau'}}));
        assert.equal(packagesFrom(path.join(root,'src')).length,0);
    } finally {fs.rmSync(root,{recursive:true,force:true});}
});
test('owning project uses nearest manifest',()=>{
    const root=fs.mkdtempSync(path.join(os.tmpdir(),'xtx-project-'));
    try {fs.mkdirSync(path.join(root,'nested/src'),{recursive:true});fs.writeFileSync(path.join(root,'xtpkg.toml'),'');fs.writeFileSync(path.join(root,'nested/xtpkg.toml'),'');assert.equal(owningProject(path.join(root,'nested/src/file.luau')),path.join(root,'nested'));}
    finally {fs.rmSync(root,{recursive:true,force:true});}
});
test('qualified maps and cached suggestions keep registry identity',()=>{
    const root=fs.mkdtempSync(path.join(os.tmpdir(),'xtx-registry-'));
    const cache=process.env.XTPKG_CACHE_DIR;
    try {
        process.env.XTPKG_CACHE_DIR=root;
        fs.mkdirSync(path.join(root,'metadata'));
        fs.mkdirSync(path.join(root,'packages/_r/pkg'),{recursive:true});
        fs.writeFileSync(path.join(root,'packages/_r/pkg/init.luau'),'return {}');
        fs.writeFileSync(path.join(root,'packages/.xtpkg-imports.json'),JSON.stringify({'tools:pkg':{path:'./_r/pkg',entry:'init.luau'}}));
        fs.writeFileSync(path.join(root,'xtpkg.toml'),'[registries]\ntools="https://example.test/tools"\n');
        fs.writeFileSync(path.join(root,'metadata','a'.repeat(64)+'.json'),JSON.stringify({
            key:'https://example.test/tools\n/index.json',data:{packages:{widget:{}}}
        }));
        assert.equal(packagesFrom(root)[0].name,'tools:pkg');
        const names=cachedPackageNames(root);
        assert.ok(names.includes('tools:widget'));
        assert.ok(!names.includes('widget'));
    } finally {
        if(cache===undefined)delete process.env.XTPKG_CACHE_DIR;else process.env.XTPKG_CACHE_DIR=cache;
        fs.rmSync(root,{recursive:true,force:true});
    }
});
