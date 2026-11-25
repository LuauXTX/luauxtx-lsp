import {test} from 'node:test';
import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import {packagesFrom,owningProject} from '../../packages';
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
