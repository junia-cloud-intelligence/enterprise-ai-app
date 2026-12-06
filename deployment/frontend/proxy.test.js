const {test}=require('node:test');
const assert=require('node:assert/strict');
const http=require('node:http');
const {createServer}=require('./server');
const {once}=require('node:events');
async function listen(server){server.listen(0,'127.0.0.1');await once(server,'listening');return `http://127.0.0.1:${server.address().port}`;}
test('proxy preserves authorization, rejects unknown paths, methods and redirects',async()=>{
 const backend=http.createServer((req,res)=>{if(req.url==='/api/documents'){res.writeHead(302,{Location:'http://example.org'});return res.end();}res.writeHead(req.headers['x-access-token']==='test'?200:401,{'content-type':'application/json'});res.end(JSON.stringify({ok:true}));});
 const url=await listen(backend);const server=createServer({backendUrl:url,assetDir:__dirname,allowLocalHttp:true});const local=await listen(server);
 try{assert.equal((await fetch(local+'/health')).status,200);assert.equal((await fetch(local+'/api/overview')).status,401);assert.equal((await fetch(local+'/api/overview',{headers:{'x-access-token':'test'}})).status,200);assert.equal((await fetch(local+'/api/documents')).status,502);assert.equal((await fetch(local+'/api/unknown')).status,404);assert.equal((await fetch(local+'/api/ask')).status,405);assert.equal((await fetch(local+'/api/ask',{method:'POST',headers:{'content-type':'application/json','x-access-token':'test'},body:'{}'})).status,200);}finally{server.closeAllConnections();backend.closeAllConnections();server.close();backend.close();}
});
