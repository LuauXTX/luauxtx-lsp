import * as path from 'node:path';
import * as fs from 'node:fs';
import * as os from 'node:os';
import {runTests,downloadAndUnzipVSCode} from '@vscode/test-electron';
import {spawn} from 'node:child_process';
async function restrictedEditor(profile:string,workspace:string,environment:NodeJS.ProcessEnv) {
    // --extensionTestsPath forces trust in some VS Code builds. A tiny test-only
    // driver in a normal isolated editor lets us test the actual trust state.
    const driver=path.join(profile,'driver');fs.mkdirSync(driver);
    const result=path.join(profile,'restricted-result.json');
    fs.writeFileSync(path.join(driver,'package.json'),JSON.stringify({name:'restricted-test-driver',publisher:'LuauXTXTests',version:'0.0.1',engines:{vscode:'^1.106.0'},main:'./index.js',activationEvents:['onStartupFinished'],capabilities:{untrustedWorkspaces:{supported:true}}}));
    fs.writeFileSync(path.join(driver,'index.js'),`exports.activate=async function(){const fs=require('node:fs'),vscode=require('vscode');try{await require(${JSON.stringify(path.resolve(__dirname,'suite/index'))}).run();fs.writeFileSync(${JSON.stringify(result)},JSON.stringify({passed:true}));}catch(error){fs.writeFileSync(${JSON.stringify(result)},JSON.stringify({passed:false,error:String(error.stack||error)}));}finally{await vscode.commands.executeCommand('workbench.action.quit');}};`);
    const executable=process.env.XTX_TEST_VSCODE??await downloadAndUnzipVSCode();
    await new Promise<void>((resolve,reject)=>{
        const child=spawn(executable,[workspace,'--new-window','--user-data-dir',path.join(profile,'data'),'--extensions-dir',path.join(profile,'extensions'),`--extensionDevelopmentPath=${path.resolve(__dirname,'../..')}`,`--extensionDevelopmentPath=${driver}`,'--disable-extensions','--disable-gpu','--skip-welcome','--skip-release-notes','--no-sandbox'],{env:environment,windowsHide:true});
        child.stdout.pipe(process.stdout);child.stderr.pipe(process.stderr);
        const timeout=setTimeout(()=>{child.kill();reject(new Error('Restricted Mode editor timed out'));},60000);
        child.on('error',error=>{clearTimeout(timeout);reject(error);});child.on('exit',()=>{clearTimeout(timeout);resolve();});
    });
    const status=JSON.parse(fs.readFileSync(result,'utf8'));if(!status.passed)throw new Error(status.error);
    console.log('Real Restricted Mode editor checks passed');
}
async function main() {
    const profile=fs.mkdtempSync(path.join(os.tmpdir(),'luauxtx-vscode-'));
    try {
        const workspace=path.join(profile,'workspace');fs.mkdirSync(workspace);
        fs.writeFileSync(path.join(workspace,'xtpkg.toml'),'[package]\nname="extension-tests"\nversion="0.1.0"\nentry="main.luau"\n');
        const untrusted=process.env.XTX_TEST_UNTRUSTED==='1';
        fs.mkdirSync(path.join(profile,'data/User'),{recursive:true});
        fs.writeFileSync(path.join(profile,'data/User/settings.json'),JSON.stringify({'security.workspace.trust.startupPrompt':'never','security.workspace.trust.enabled':true,'extensions.autoCheckUpdates':false,'extensions.autoUpdate':false}));
        if(untrusted){fs.mkdirSync(path.join(workspace,'.vscode'));fs.writeFileSync(path.join(workspace,'.vscode/settings.json'),JSON.stringify({'luauxtx.lsp.path':path.join(profile,'untrusted-missing-executable')}));}
        const env:NodeJS.ProcessEnv={...process.env,XTPKG_CACHE_DIR:path.join(profile,'cache'),XTPKG_CONFIG_HOME:path.join(profile,'config'),XTPKG_GLOBAL_DIR:path.join(profile,'global')};delete env.ELECTRON_RUN_AS_NODE;
        delete process.env.ELECTRON_RUN_AS_NODE;
        if(untrusted){await restrictedEditor(profile,workspace,env);return;}
        await runTests({extensionDevelopmentPath:path.resolve(__dirname,'../..'),extensionTestsPath:path.resolve(__dirname,'suite/index'),
            vscodeExecutablePath:process.env.XTX_TEST_VSCODE||undefined,
            launchArgs:[workspace,'--user-data-dir',path.join(profile,'data'),'--extensions-dir',path.join(profile,'extensions'),...untrusted?[]:['--disable-workspace-trust'],'--disable-extensions','--disable-gpu','--skip-welcome','--skip-release-notes','--no-sandbox'],
            extensionTestsEnv:env});
    }finally{fs.rmSync(profile,{recursive:true,force:true,maxRetries:10,retryDelay:100});}
}
main().catch(error=>{console.error(error);process.exit(1);});
