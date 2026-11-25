"""Install real local source packages using XTPKG, then analyze without tools.

Package manager/runtime invocations occur only in this explicit test runner.
The language server itself never invokes either program.
"""
import argparse,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
from lsp_client import Client,position
def run(args,cwd,env):
    result=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=240)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    return result.stdout
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--xtpkg',type=Path,required=True);p.add_argument('--xtgui',type=Path,required=True);p.add_argument('--xtest',type=Path,required=True);p.add_argument('--pretty',type=Path,required=True);p.add_argument('--gui',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='xtx real package test ') as temp:
        root=Path(temp).resolve();project=root/'consumer';project.mkdir()
        env={**os.environ,'XTPKG_CACHE_DIR':str(root/'cache'),'XTPKG_CONFIG_HOME':str(root/'config'),'XTPKG_GLOBAL_DIR':str(root/'global'),'GIT_TERMINAL_PROMPT':'0','PYTHONDONTWRITEBYTECODE':'1'}
        dependencies={}
        for name in ['xtgui','xtest','pretty']:
            source=root/(name+' source');run(['git','-c','core.hooksPath=','clone','--local','--no-hardlinks',getattr(a,name).resolve(),source],root,env)
            dependencies[name]='path:'+source.as_posix()
        manifest='[package]\nname="lsp-consumer"\nversion="0.1.0"\nentry="main.luau"\n[dependencies]\n'+''.join(json.dumps(name)+'='+json.dumps(spec)+'\n' for name,spec in dependencies.items())
        (project/'xtpkg.toml').write_text(manifest,encoding='utf8');main=project/'main.luau';main.write_text('')
        command=[a.runtime.resolve(),a.xtpkg.resolve()/'src/main.luau'];run([*command,'install'],project,env);run([*command,'install','--frozen'],project,env)
        original_lock=(project/'xtpkg.lock').read_bytes()
        # Runtime confirms actual bare imports; no windows/events are opened.
        main.write_text('local gui=require("xtgui")\nlocal pretty=require("pretty")\nlocal t=require("xtest")\nassert(gui.state(5):get()==5)\nassert(type(pretty.format({a=1}))=="string")\nassert(type(t.create)=="function")\nprint("bare package runtime imports passed")')
        print(run([a.runtime.resolve(),main],project,env).strip())
        config={'xtxAnalysisMode':'nonstrict','index':{'enabled':True,'maxFiles':5000},'completion':{'enableFragmentAutocomplete':False,'imports':{'enabled':True,'suggestRequires':True}}}
        with Client(a.server.resolve(),project,config) as client:
            version=0
            def change(text):
                nonlocal version
                version+=1
                if version==1:client.open(main,text)
                else:client.change(main,text,version)
            def completion(text,needle,offset=0):return client.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':position(text,needle,offset)})
            text='--!strict\nlocal gui=require("xtgui")\ngui.';change(text)
            items=completion(text,'gui.',4);labels={i['label'] for i in items}
            assert {'createApp','Button','Row','Column','Text','state'}<=labels,labels
            text='--!strict\nlocal gui=require("xtgui")\nlocal app=gui.createApp({\n    \n})';change(text)
            items=client.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':3,'character':4}})
            assert {'title','width','height','theme'}<={i['label'] for i in items},items
            text='--!strict\nlocal gui=require("xtgui")\nlocal count=gui.state(0)\ncount:';change(text)
            items=completion(text,'count:',6);assert {'get','set','update'}<={i['label'] for i in items},items
            text='--!strict\nlocal gui=require("xtgui")\nlocal count=gui.state(0)\nlocal app=gui.createApp({title=123})\ncount:set("wrong")';change(text)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            assert any(i['range']['start']['line']==3 and 'string' in i['message'] for i in diagnostics['items']),diagnostics
            assert any(i['range']['start']['line']==4 and 'number' in i['message'] for i in diagnostics['items']),diagnostics
            for package,expected in [('pretty','format'),('xtest','create')]:
                text=f'local package=require("{package}")\npackage.';change(text)
                items=completion(text,'package.',8);assert any(i['label']==expected for i in items),(package,items)
                definition=client.request('textDocument/definition',{'textDocument':{'uri':main.as_uri()},'position':position(text,package,2)})
                assert '/packages/' in json.dumps(definition).replace('\\','/'),definition
            example=(Path(__file__).resolve().parents[1]/'examples/ecosystem/main.luau').read_text(encoding='utf8')
            change(example)
            diagnostics=client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}})
            assert not [i for i in diagnostics['items'] if i.get('severity')==1],diagnostics
        assert (project/'xtpkg.lock').read_bytes()==original_lock,'Analysis modified the lockfile'
        if a.gui:
            shutil.copy2(Path(__file__).resolve().parents[1]/'examples/ecosystem/main.luau',main)
            output=run([a.runtime.resolve(),main,'--smoke'],project,env)
            assert 'ecosystem smoke: two completed frames' in output,output
            print('Installed ecosystem example opened, rendered and closed a real native window successfully')
        print('Real XTPKG integration passed: install/frozen, runtime imports, XTGUI fields/options/state/errors, Pretty/XTest inference and package navigation')
if __name__=='__main__':main()
