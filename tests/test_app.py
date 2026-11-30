import io,json,tempfile,unittest
from pathlib import Path
from app import create_app
from store import money,Invalid

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'test.db';self.app=create_app(self.path)
    def tearDown(self): self.temp.cleanup()
    def call(self,method,path,data=None,origin=None,ctype='application/json'):
        raw=json.dumps(data).encode() if data is not None else b''; captured=[]
        env={'REQUEST_METHOD':method,'PATH_INFO':path,'CONTENT_TYPE':ctype,'CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw),'HTTP_HOST':'localhost'}
        if origin:env['HTTP_ORIGIN']=origin
        body=b''.join(self.app(env,lambda status,headers:captured.append((status,headers))))
        return int(captured[0][0].split()[0]),json.loads(body) if 'application/json' in dict(captured[0][1])['Content-Type'] else body
    def project(self):return self.call('POST','/api/projects',{'name':'Test','client':'Client','budget':'1200.10'})[1]['id']
    def request(self,p):return self.call('POST',f'/api/projects/{p}/requests',{'title':'New feature','description':'A scope change','hours':3,'rate':'75.25'})[1]['id']
    def step(self,r,s):return self.call('POST',f'/api/requests/{r}/transition',{'status':s,'note':'Decision'})
    def test_empty(self):self.assertEqual(self.call('GET','/api/projects'),(200,[]))
    def test_project(self):p=self.project();self.assertEqual(self.call('GET',f'/api/projects/{p}')[1]['project']['budget'],120010)
    def test_workflow(self):
        p=self.project();r=self.request(p);self.assertEqual(self.step(r,'submitted')[0],200);self.assertEqual(self.call('GET',f'/api/projects/{p}')[1]['summary']['pending'],22575);self.assertEqual(self.step(r,'approved')[0],200)
        result=self.call('GET',f'/api/projects/{p}')[1];self.assertEqual(result['summary']['approved'],22575);self.assertEqual(result['summary']['pending'],0);self.assertEqual([e['action'] for e in result['requests'][0]['events']],['draft','submitted','approved'])
    def test_reject(self):p=self.project();r=self.request(p);self.step(r,'submitted');self.step(r,'rejected');self.assertEqual(self.call('GET',f'/api/projects/{p}')[1]['summary']['approved'],0)
    def test_invalid_transition(self):p=self.project();r=self.request(p);self.assertEqual(self.step(r,'approved')[0],409);self.assertEqual(len(self.call('GET',f'/api/projects/{p}')[1]['requests'][0]['events']),1)
    def test_final_immutable(self):p=self.project();r=self.request(p);self.step(r,'submitted');self.step(r,'approved');self.assertEqual(self.step(r,'rejected')[0],409)
    def test_validation(self):self.assertEqual(self.call('POST','/api/projects',{'name':'','client':'x','budget':-1})[0],400)
    def test_bad_hours(self):p=self.project();self.assertEqual(self.call('POST',f'/api/projects/{p}/requests',{'title':'A','description':'B','hours':1.5,'rate':20})[0],400)
    def test_missing(self):self.assertEqual(self.call('GET','/api/projects/99')[0],404)
    def test_persistence(self):p=self.project();self.app=create_app(self.path);self.assertEqual(self.call('GET',f'/api/projects/{p}')[0],200)
    def test_origin(self):self.assertEqual(self.call('POST','/api/projects',{},origin='https://example.com')[0],403)
    def test_content_type(self):self.assertEqual(self.call('POST','/api/projects',{},ctype='text/plain')[0],415)
    def test_money(self):
        self.assertEqual(money('0.10','x'),10)
        for value in ['NaN','Infinity','1.001',-1,True]:
            with self.subTest(value=value),self.assertRaises(Invalid):money(value,'x')
    def test_static(self):self.assertIn(b'ScopeLedger',self.call('GET','/')[1]);self.assertEqual(self.call('GET','/schema.sql')[0],404)
    def test_seed(self):self.app=create_app(self.path,True);self.assertEqual(len(self.call('GET','/api/projects')[1]),2);self.app=create_app(self.path,True);self.assertEqual(len(self.call('GET','/api/projects')[1]),2)
if __name__=='__main__':unittest.main()
