import * as vscode from 'vscode';
import {spawn} from 'node:child_process';
import {config} from './configuration';
import {findExecutable} from './tools';
export function registerFormatting(context:vscode.ExtensionContext) {
    context.subscriptions.push(vscode.languages.registerDocumentFormattingEditProvider([{language:'luau'},{language:'lua'}],{
        async provideDocumentFormattingEdits(document,_options,token) {
            if(!vscode.workspace.isTrusted||!config(document.uri).get<boolean>('formatting.enabled',true))return [];
            const setting=config(document.uri).get<string>('formatting.path','auto');const executable=setting==='auto'?findExecutable(process.platform==='win32'?['stylua.exe']:['stylua']):setting;
            if(!executable){void vscode.window.showWarningMessage('Install StyLua or set luauxtx.formatting.path to enable formatting.');return [];}
            const text=document.getText();if(Buffer.byteLength(text)>2*1024*1024)throw new Error('Document exceeds 2 MiB formatting limit');
            const version=document.version;
            const result=await new Promise<string>((resolve,reject)=>{
                const child=spawn(executable,['--stdin-filepath',document.uri.fsPath,'-'],{cwd:vscode.workspace.getWorkspaceFolder(document.uri)?.uri.fsPath,windowsHide:true});
                let output='',errors='';const cancel=token.onCancellationRequested(()=>child.kill());
                const timer=setTimeout(()=>child.kill(),15000);
                child.stdout.on('data',chunk=>{output+=chunk;if(Buffer.byteLength(output)>4*1024*1024)child.kill();});
                child.stderr.on('data',chunk=>{if(errors.length<16384)errors+=chunk;});
                child.on('error',reject);child.on('close',code=>{clearTimeout(timer);cancel.dispose();code===0?resolve(output):reject(new Error(`StyLua failed: ${errors}`));});
                child.stdin.on('error',()=>{});child.stdin.end(text);
            });
            if(token.isCancellationRequested||document.version!==version)return [];
            return [vscode.TextEdit.replace(new vscode.Range(document.positionAt(0),document.positionAt(text.length)),result)];
        },
    }));
}
