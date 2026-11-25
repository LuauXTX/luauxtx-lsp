import * as vscode from 'vscode';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { LanguageClient, CloseAction, ErrorAction, State, Trace, vsdiag } from 'vscode-languageclient/node';
import {analysisSettings,config} from './configuration';

export class Server {
    client?: LanguageClient;
    readonly output=vscode.window.createOutputChannel('LuauXTX Language Server',{log:true});
    private status=vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left,20);
    private restarts: number[]=[];
    private stopping=false;
    private subscriptions:vscode.Disposable[]=[];
    constructor(private context:vscode.ExtensionContext) {
        this.status.command='luauxtx.showOutput';this.status.name='LuauXTX language server';this.status.text='LuauXTX: Starting';this.status.show();
        context.subscriptions.push(this.output,this.status);
    }
    async start():Promise<void> {
        if(this.client||!config().get<boolean>('lsp.enabled',true))return;
        const selected=vscode.workspace.isTrusted?config().get<string>('lsp.path','auto'):'auto';
        const bundled=this.context.asAbsolutePath(path.join('bin',`${process.platform}-${process.arch}`,'luauxtx-lsp'+(process.platform==='win32'?'.exe':'')));
        const executable=selected==='auto'?bundled:selected;
        if(!fs.existsSync(executable)) {
            this.status.text='LuauXTX: Error';this.output.appendLine(`Language server missing: ${executable}`);
            void vscode.window.showErrorMessage('LuauXTX server is missing. Install a platform VSIX, or select an existing server with luauxtx.lsp.path.');return;
        }
        this.stopping=false;
        const watches=['**/*.{luau,lua}','**/xtpkg.toml','**/xtpkg.lock','**/packages/.xtpkg-imports.json','**/.luaurc'].map(glob=>vscode.workspace.createFileSystemWatcher(glob));
        this.subscriptions.push(...watches);
        const client=new LanguageClient('LuauXTX',{command:executable,args:['lsp']},{
            documentSelector:[{language:'luau',scheme:'file'},{language:'lua',scheme:'file'},{language:'luau',scheme:'untitled'}],
            outputChannel:this.output,traceOutputChannel:this.output,
            synchronize:{configurationSection:'luauxtx',fileEvents:watches},
            middleware:{provideDiagnostics:(document,previous,token,next)=>{
                const uri=document instanceof vscode.Uri?document:document.uri;
                if(!config(uri).get<boolean>('analysis.diagnostics',true))return {kind:vsdiag.DocumentDiagnosticReportKind.full,items:[]};
                return next(document,previous,token);
            },workspace:{configuration:async(params,_token,next)=>{
                return Promise.all(params.items.map(async item=>{
                    if(item.section==='luau-lsp'||item.section==='')return analysisSettings(item.scopeUri?vscode.Uri.parse(item.scopeUri):undefined);
                    const values=await next({items:[item]},_token);return Array.isArray(values)?values[0]:undefined;
                }));
            }},handleDiagnostics:(uri,diagnostics,next)=>next(uri,config(uri).get<boolean>('analysis.diagnostics',true)?diagnostics:[])},
            errorHandler:{error:()=>({action:ErrorAction.Continue}),closed:()=>{
                if(this.stopping)return {action:CloseAction.DoNotRestart};
                const now=Date.now();this.restarts=this.restarts.filter(time=>now-time<60000);this.restarts.push(now);
                this.status.text=this.restarts.length<=3?'LuauXTX: Restarting':'LuauXTX: Error';
                if(this.restarts.length>3)void vscode.window.showErrorMessage('LuauXTX server stopped repeatedly. See the LuauXTX output channel.');
                return {action:this.restarts.length<=3?CloseAction.Restart:CloseAction.DoNotRestart};
            }},
        });
        this.client=client;
        this.subscriptions.push(client.onDidChangeState(event=>{
            this.status.text=event.newState===State.Running?'LuauXTX: Ready':event.newState===State.Starting?'LuauXTX: Starting':this.restarts.length>3?'LuauXTX: Error':'LuauXTX: Stopped';
        }));
        try {
            await client.start();
            client.onNotification('$/progress',(params:{value?:{kind?:string;title?:string}})=>{
                if(params.value?.kind==='begin')this.status.text='LuauXTX: Indexing';
                else if(params.value?.kind==='end')this.status.text='LuauXTX: Ready';
            });
            await this.applySettings();
        } catch(error) {
            try {await client.dispose();}catch{/* A failed transport can already be closed. */}
            for(const subscription of this.subscriptions)subscription.dispose();this.subscriptions=[];
            this.output.appendLine(`Server startup failed: ${String(error)}`);this.status.text='LuauXTX: Error';
            void vscode.window.showErrorMessage('LuauXTX language server failed to start. See LuauXTX output.');
            this.client=undefined;
        }
    }
    async applySettings() {
        const trace=config().get<string>('trace.server','off');
        await this.client?.setTrace(trace==='verbose'?Trace.Verbose:trace==='messages'?Trace.Messages:Trace.Off);
        if(this.client)await this.client.sendNotification('workspace/didChangeConfiguration',{settings:{}});
    }
    async stop() {
        this.stopping=true;const client=this.client;this.client=undefined;
        if(client)await client.stop();
        for(const subscription of this.subscriptions)subscription.dispose();this.subscriptions=[];
    }
    async restart(){await this.stop();this.restarts=[];await this.start();}
}
