"""Single-operator demo WSGI API. Do not expose private client data on public instances."""
import json, os, re
from pathlib import Path
from wsgiref.simple_server import make_server
from store import Store, Invalid, Missing, Conflict
ROOT=Path(__file__).parent

def create_app(path,seed=False):
    store=Store(path); store.init(seed)
    def app(env,start):
        def respond(status,body,ctype='application/json; charset=utf-8'):
            if not isinstance(body,bytes): body=json.dumps(body,allow_nan=False).encode()
            start(status,[('Content-Type',ctype),('Content-Length',str(len(body))),('X-Content-Type-Options','nosniff'),('Cache-Control','no-store'),('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),('Referrer-Policy','no-referrer')]); return [body]
        method=env['REQUEST_METHOD']; url=env.get('PATH_INFO','/')
        try:
            if method=='GET' and url in ('/','/app.js','/styles.css','/favicon.svg'):
                f={'/':'index.html','/app.js':'app.js','/styles.css':'styles.css','/favicon.svg':'favicon.svg'}[url]
                mime={'index.html':'text/html','app.js':'text/javascript','styles.css':'text/css','favicon.svg':'image/svg+xml'}[f]
                return respond('200 OK',(ROOT/'static'/f).read_bytes(),mime+'; charset=utf-8')
            data={}
            if method=='POST':
                # Reject cross-origin form posts and non-JSON bodies; no CORS is enabled.
                origin=env.get('HTTP_ORIGIN'); host=env.get('HTTP_HOST','')
                if origin and origin not in ('http://'+host,'https://'+host): return respond('403 Forbidden',{'error':'Cross-origin writes are not allowed.'})
                if env.get('CONTENT_TYPE','').split(';')[0]!='application/json': return respond('415 Unsupported Media Type',{'error':'Use application/json.'})
                try: length=int(env.get('CONTENT_LENGTH') or 0)
                except ValueError: raise Invalid('Invalid content length.')
                if not 0<length<=16384: return respond('413 Payload Too Large',{'error':'Invalid or oversized request body.'})
                try: data=json.loads(env['wsgi.input'].read(length))
                except (ValueError,UnicodeError): raise Invalid('Malformed JSON.')
                if not isinstance(data,dict): raise Invalid('Expected a JSON object.')
            if url=='/api/projects':
                if method=='GET': return respond('200 OK',store.projects())
                if method=='POST': return respond('201 Created',store.create_project(data))
            m=re.fullmatch(r'/api/projects/(\d{1,12})',url)
            if m and method=='GET': return respond('200 OK',store.project(int(m[1])))
            m=re.fullmatch(r'/api/projects/(\d{1,12})/requests',url)
            if m and method=='POST': return respond('201 Created',store.create_request(int(m[1]),data))
            m=re.fullmatch(r'/api/requests/(\d{1,12})/transition',url)
            if m and method=='POST': return respond('200 OK',store.transition(int(m[1]),data))
            return respond('404 Not Found',{'error':'Route not found.'})
        except Invalid as e: return respond('400 Bad Request',{'error':str(e)})
        except Missing as e: return respond('404 Not Found',{'error':str(e)})
        except Conflict as e: return respond('409 Conflict',{'error':str(e)})
        except Exception:
            import traceback; traceback.print_exc()
            return respond('500 Internal Server Error',{'error':'Unexpected server error.'})
    return app

def from_env():
    return create_app(os.getenv('SCOPE_DB',str(ROOT/'scopeledger.db')),os.getenv('SCOPE_SEED','1')=='1')

if __name__=='__main__':
    with make_server(os.getenv('HOST','127.0.0.1'),int(os.getenv('PORT','8000')),from_env()) as server:
        print('ScopeLedger listening on port',server.server_port,flush=True); server.serve_forever()
