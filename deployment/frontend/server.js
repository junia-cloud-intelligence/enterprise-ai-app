'use strict';
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const staticFiles = new Map([
  ['/', ['index.html', 'text/html; charset=utf-8']],
  ['/static/app.js', ['app.js', 'text/javascript; charset=utf-8']],
  ['/static/style.css', ['style.css', 'text/css; charset=utf-8']]
]);
const api = new Map([['/api/config','GET'],['/api/overview','GET'],['/api/documents','GET'],['/api/ask','POST']]);
function json(res, status, detail) {
  res.writeHead(status, {'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});
  res.end(JSON.stringify({detail}));
}
function createServer({backendUrl, assetDir, allowLocalHttp=false}) {
  const base = new URL(backendUrl);
  if ((base.protocol !== 'https:' && !(allowLocalHttp && base.protocol === 'http:' && ['localhost','127.0.0.1'].includes(base.hostname))) || base.username || base.password || base.pathname !== '/' || base.search || base.hash) throw new Error('Invalid backend origin');
  return http.createServer(async (req,res) => {
    try {
      const route = req.url;
      if (route === '/health' && req.method === 'GET') {res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'}); return res.end('{"status":"ok"}');}
      if (staticFiles.has(route) && ['GET','HEAD'].includes(req.method)) {
        const [file,mime] = staticFiles.get(route);
        const body = await fs.promises.readFile(path.join(assetDir,file));
        res.writeHead(200,{'Content-Type':mime,'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'});
        return res.end(req.method === 'HEAD' ? undefined : body);
      }
      if (!api.has(route)) return json(res,404,'Not found');
      if (api.get(route)!==req.method) return json(res,405,'Method not allowed');
      const headers = {'Accept':'application/json'};
      if (typeof req.headers['x-access-token']==='string') headers['x-access-token']=req.headers['x-access-token'];
      let body;
      if (req.method==='POST') {
        if (!(req.headers['content-type']||'').toLowerCase().startsWith('application/json')) return json(res,415,'JSON required');
        const chunks=[]; let bytes=0;
        for await (const chunk of req) {
          bytes+=chunk.length;
          if(bytes>32768) {json(res,413,'Request too large'); return;}
          chunks.push(chunk);
        }
        body=Buffer.concat(chunks); headers['Content-Type']='application/json';
      }
      const response=await fetch(new URL(route,base),{method:req.method,headers,body,redirect:'manual',signal:AbortSignal.timeout(180000)});
      if (response.status>=300 && response.status<400) return json(res,502,'Unexpected backend redirect');
      if (!(response.headers.get('content-type')||'').includes('application/json')) return json(res,502,'Unexpected backend response');
      const data=await response.text();
      res.writeHead(response.status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});
      res.end(data);
    } catch (error) {if (!res.headersSent) json(res,error.name==='TimeoutError'?504:502,'Backend or frontend temporarily unavailable'); else res.end();}
  });
}
if(require.main===module) {
  const server=createServer({backendUrl:process.env.BACKEND_BASE_URL,assetDir:path.join(__dirname,'frontend')});
  server.listen(Number(process.env.PORT||8080),'0.0.0.0');
}
module.exports={createServer};
