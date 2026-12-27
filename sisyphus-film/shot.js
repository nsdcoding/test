// node shot.js sheet out.jpg t1 t2 ...   |   node shot.js render a b out.mp4   (frames a..b-1 at 30 fps)
const {chromium}=require('playwright'),{spawn}=require('child_process'),http=require('http'),fs=require('fs'),path=require('path');
const ROOT=__dirname, MIME={'.js':'text/javascript','.html':'text/html','.otf':'font/otf','.json':'application/json'};
const srv=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':MIME[path.extname(f)]||'application/octet-stream'});r.end(d)})});
srv.listen(0,async()=>{const port=srv.address().port;const[m,...a]=process.argv.slice(2);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:1920,height:1080}});
p.on('pageerror',e=>{console.log('ERR',e.message);process.exitCode=1});p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text())});
await p.goto(`http://localhost:${port}/web/index.html`);await p.waitForFunction('window.READY',null,{timeout:120000});
if(m=='sheet'){const[o,...t]=a;const r=await p.evaluate(async T=>{const n=3,w=640,h=360,s=document.createElement('canvas');s.width=w*n;s.height=h*Math.ceil(T.length/n);const q=s.getContext('2d');
  for(const [i,t] of T.entries()){frame(t);q.drawImage(CV,(i%n)*w,Math.floor(i/n)*h,w,h);q.fillStyle='#ff0';q.font='18px Arial';q.fillText(t.toFixed(1),(i%n)*w+w-56,Math.floor(i/n)*h+20)}return s.toDataURL('image/jpeg',.88)},t.map(Number));
  fs.writeFileSync(o,Buffer.from(r.split(',')[1],'base64'))}
else if(m=='eval'){console.log(await p.evaluate(a[0]))}
else if(m=='still'){const[o,t]=a;const r=await p.evaluate(t=>{frame(t);return CV.toDataURL('image/jpeg',.92)},+t);fs.writeFileSync(o,Buffer.from(r.split(',')[1],'base64'))}
else{const[s,e,o]=a;const f=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r','30','-i','-','-vf','scale=in_range=full:out_range=tv','-c:v','libx264','-threads','1','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-r','30',o],{stdio:['pipe','inherit','inherit']});
  for(let i=+s;i<+e;i+=4){const r=await p.evaluate(([i,e])=>{const o=[];for(let j=i;j<Math.min(e,i+4);j++){frame(j/30);o.push(CV.toDataURL('image/jpeg',.94).split(',')[1])}return o},[i,+e]);
    for(const x of r)if(!f.stdin.write(Buffer.from(x,'base64')))await new Promise(k=>f.stdin.once('drain',k))}
  f.stdin.end();await new Promise(k=>f.on('close',k))}
await b.close();srv.close()});
