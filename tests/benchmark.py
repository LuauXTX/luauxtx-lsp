"""Measure real indexing and warm semantic requests; no synthetic LSP replies."""
import argparse,ctypes,json,os,platform,statistics,sys,tempfile,time
from pathlib import Path
sys.dont_write_bytecode=True
from lsp_client import Client
def memory(pid):
    if os.name=='nt':
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(key,ctypes.c_size_t) for key in ['peakWorkingSet','workingSet','quotaPeakPaged','quotaPaged','quotaPeakNonpaged','quotaNonpaged','pagefile','peakPagefile']]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.CloseHandle.argtypes=[wintypes.HANDLE];psapi=ctypes.WinDLL('psapi');psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
        handle=kernel.OpenProcess(0x410,False,pid)
        try:
            counters=Counters();counters.cb=ctypes.sizeof(counters)
            return round(counters.workingSet/1024/1024,2) if psapi.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb) else None
        finally:kernel.CloseHandle(handle)
    try:
        for line in Path(f'/proc/{pid}/status').read_text().splitlines():
            if line.startswith('VmRSS:'):return round(int(line.split()[1])/1024,2)
    except OSError:pass
    return None
def summary(samples):
    ordered=sorted(samples);return {'p50_ms':round(statistics.median(samples),2),'p95_ms':round(ordered[max(0,int(len(ordered)*.95)-1)],2),'samples':len(samples)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--server',required=True,type=Path);p.add_argument('--out',type=Path);p.add_argument('--sizes',type=int,nargs='+',default=[100,1000,5000]);p.add_argument('--evaluation',action='store_true');args=p.parse_args()
    results={'platform':platform.platform(),'architecture':platform.machine(),'cpu_count':os.cpu_count(),'scenarios':[]}
    for count in args.sizes:
        with tempfile.TemporaryDirectory(prefix='xtx benchmark ') as temp:
            root=Path(temp).resolve();modules=root/'modules';modules.mkdir()
            for index in range(count):(modules/f'm{index}.luau').write_text(f'local M={{}}\nfunction M.calculate(a:number,b:number):number return a+b+{index} end\nreturn M\n')
            main=root/'main.luau';text='--!strict\nlocal module=require("./modules/m0")\nlocal result=module.calculate(1,2)\n'
            if args.evaluation:
                text=text.replace('local module=require("./modules/m0")','local function path(n:number) return "./modules/m"..n end local module=require(path(0))')
            main.write_text(text)
            start=time.perf_counter()
            with Client(args.server.resolve(),root,{'xtxEvaluation':{'enabled':args.evaluation},'index':{'enabled':True,'maxFiles':10000},'completion':{'enableFragmentAutocomplete':False}}) as client:
                client.open(main,text);client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}},timeout=90)
                cold=(time.perf_counter()-start)*1000;hover=[];diagnostics=[];completion=[]
                indexing_hover=[]
                while not any(e.get('method')=='window/logMessage' and e.get('params',{}).get('message','').startswith('Indexed ') for e in client.events):
                    if time.perf_counter()-start>120:raise TimeoutError('Background indexing failed to finish')
                    begin=time.perf_counter();client.request('textDocument/hover',{'textDocument':{'uri':main.as_uri()},'position':{'line':2,'character':23}});indexing_hover.append((time.perf_counter()-begin)*1000)
                    time.sleep(.05)
                indexed=(time.perf_counter()-start)*1000
                for index in range(20):
                    begin=time.perf_counter();result=client.request('textDocument/hover',{'textDocument':{'uri':main.as_uri()},'position':{'line':2,'character':23}});hover.append((time.perf_counter()-begin)*1000);assert result
                    begin=time.perf_counter();client.request('textDocument/diagnostic',{'textDocument':{'uri':main.as_uri()}});diagnostics.append((time.perf_counter()-begin)*1000)
                    changed=text+'module.\n';client.change(main,changed,2+index*2)
                    begin=time.perf_counter();items=client.request('textDocument/completion',{'textDocument':{'uri':main.as_uri()},'position':{'line':3,'character':7}});completion.append((time.perf_counter()-begin)*1000);assert any(i['label']=='calculate' for i in items)
                    client.change(main,text,3+index*2)
                item={'module_files':count,'evaluation':args.evaluation,'cold_first_diagnostics_ms':round(cold,2),'full_background_index_ms':round(indexed,2),'hover':summary(hover),'diagnostics':summary(diagnostics),'edit_completion':summary(completion),'working_set_mib':memory(client.process.pid)}
                item['index_stats']=[message.get('params',{}).get('message') for message in client.events if message.get('method')=='window/logMessage' and message.get('params',{}).get('message','').startswith('Indexed ')]
                if indexing_hover:item['hover_while_indexing']=summary(indexing_hover)
                results['scenarios'].append(item);print(json.dumps(item),flush=True)
    if args.out:args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
