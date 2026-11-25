import {test} from 'node:test';
import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import {launcherTool} from '../../tools';
test('generated Windows launcher is decoded without shell execution',()=>{
    const root=fs.mkdtempSync(path.join(os.tmpdir(),'xtx-launcher-'));
    try {
        const exe=path.join(root,'runtime.exe'),script=path.join(root,'bootstrap.luau'),cmd=path.join(root,'xtpkg.cmd');
        fs.writeFileSync(exe,'');fs.writeFileSync(script,'');fs.writeFileSync(cmd,`@echo off\n"${exe}" "${script}" %*\n`);
        assert.deepEqual(launcherTool(cmd),{command:exe,args:[script]});
        fs.writeFileSync(cmd,`"${exe}" & echo MALICIOUS\n`);assert.equal(launcherTool(cmd),undefined);
    }finally{fs.rmSync(root,{recursive:true,force:true});}
});
