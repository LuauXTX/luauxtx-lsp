"""Small real JSON-RPC client used by integration tests and benchmarks."""
from __future__ import annotations
import json
import queue
import subprocess
import threading
import time

class Client:
    def __init__(self, executable, root, settings=None, additional_roots=(), arguments=()):
        self.process=subprocess.Popen([str(executable),'lsp',*arguments],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.pending={};self.events=[];self.messages=queue.Queue();self.next_id=0;self.settings=settings or {}
        self.errors=[]
        threading.Thread(target=self._read,daemon=True).start()
        threading.Thread(target=lambda:self.errors.extend(iter(self.process.stderr.readline,b'')),daemon=True).start()
        self.initialize=self.request('initialize',{'processId':None,'rootUri':root.as_uri(),'workspaceFolders':[{'uri':folder.as_uri(),'name':folder.name} for folder in [root,*additional_roots]],
            'capabilities':{'workspace':{'configuration':True},'textDocument':{'completion':{'completionItem':{'snippetSupport':True}},'diagnostic':{}}}})
        self.notify('initialized',{})
    def _read(self):
        try:
            while True:
                headers={}
                while True:
                    line=self.process.stdout.readline()
                    if not line:
                        self.messages.put({'transportError':f'EOF; exit={self.process.wait()}'});return
                    if line in (b'\r\n',b'\n'):break
                    key,value=line.decode('ascii').split(':',1);headers[key.lower()]=value.strip()
                length=int(headers['content-length']);body=self.process.stdout.read(length)
                self.messages.put(json.loads(body))
        except Exception as error:self.messages.put({'transportError':str(error)})
    def send(self,message):
        body=json.dumps({'jsonrpc':'2.0',**message},ensure_ascii=False).encode('utf-8')
        self.process.stdin.write(f'Content-Length: {len(body)}\r\n\r\n'.encode()+body);self.process.stdin.flush()
    def notify(self,method,params):self.send({'method':method,'params':params})
    def request(self,method,params,timeout=30):
        self.next_id+=1;identity=self.next_id;self.send({'id':identity,'method':method,'params':params})
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if identity in self.pending:
                result=self.pending.pop(identity)
                if 'error' in result:raise RuntimeError(result['error'])
                return result.get('result')
            try:message=self.messages.get(timeout=max(0.01,deadline-time.monotonic()))
            except queue.Empty:break
            if 'method' in message and 'id' in message:
                incoming_method=message['method'];result=None
                if incoming_method=='workspace/configuration':result=[self.settings for _ in message['params']['items']]
                self.send({'id':message['id'],'result':result})
            elif 'transportError' in message:raise RuntimeError(f"{message}; events={self.events[-8:]}; stderr={self.errors[-5:]}")
            elif 'id' in message:self.pending[message['id']]=message
            else:self.events.append(message)
        raise TimeoutError(f'{method}: server did not reply; stderr={self.errors[-5:]}')
    def open(self,path,text,version=1):
        self.notify('textDocument/didOpen',{'textDocument':{'uri':path.as_uri(),'languageId':'luau','version':version,'text':text}})
    def change(self,path,text,version):
        self.notify('textDocument/didChange',{'textDocument':{'uri':path.as_uri(),'version':version},'contentChanges':[{'text':text}]})
    def close(self):
        try:
            if self.process.poll() is None:
                self.request('shutdown',{});self.notify('exit',{});self.process.wait(timeout=10)
        finally:
            if self.process.poll() is None:self.process.kill();self.process.wait()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

def position(text,needle,offset=0):
    index=text.index(needle)+offset;prefix=text[:index];line=prefix.count('\n');tail=prefix.rsplit('\n',1)[-1]
    return {'line':line,'character':len(tail.encode('utf-16-le'))//2}
