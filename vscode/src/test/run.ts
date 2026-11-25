import * as path from 'node:path';
import * as fs from 'node:fs';
import * as os from 'node:os';
import {runTests} from '@vscode/test-electron';
async function main() {
    const profile=fs.mkdtempSync(path.join(os.tmpdir(),'luauxtx-vscode-'));
    try {
        const workspace=path.join(profile,'workspace');fs.mkdirSync(workspace);
        fs.writeFileSync(path.join(workspace,'xtpkg.toml'),'[package]\nname="extension-tests"\nversion="0.1.0"\nentry="main.luau"\n');
        const env={...process.env};delete env.ELECTRON_RUN_AS_NODE;
        delete process.env.ELECTRON_RUN_AS_NODE;
        await runTests({extensionDevelopmentPath:path.resolve(__dirname,'../..'),extensionTestsPath:path.resolve(__dirname,'suite/index'),
            vscodeExecutablePath:process.env.XTX_TEST_VSCODE||undefined,
            launchArgs:[workspace,'--user-data-dir',path.join(profile,'data'),'--extensions-dir',path.join(profile,'extensions'),'--disable-workspace-trust','--disable-gpu','--skip-welcome','--skip-release-notes','--no-sandbox'],
            extensionTestsEnv:env});
    }finally{fs.rmSync(profile,{recursive:true,force:true,maxRetries:10,retryDelay:100});}
}
main().catch(error=>{console.error(error);process.exit(1);});
