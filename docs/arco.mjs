// Arc length represents overdue and current principal as fractions of the open balance.
const tau=Math.PI*2
const start=164*Math.PI/180
const sweep=212*Math.PI/180
const clamp=x=>Math.min(1,Math.max(0,x))
const color=(h,s,l,a=1)=>`hsla(${h},${s}%,${l}%,${a})`
const at=(a,r)=>[600+Math.cos(a)*r,552+Math.sin(a)*r]

function polygon(cx,vertices,fill,stroke,width=1){
 cx.beginPath()
 for(const [i,p] of vertices.entries())i?cx.lineTo(...p):cx.moveTo(...p)
 cx.closePath()
 if(fill){cx.fillStyle=fill;cx.fill()}
 if(stroke){cx.strokeStyle=stroke;cx.lineWidth=width;cx.stroke()}
}
function pane(cx,stage,index,number,due){
 const step=sweep/number
 const f=index/number
 const a=start+sweep*f
 const twist=.48*Math.sin(3*a+stage*2)+.17*Math.cos(a*7)
 const tilt=twist+.4
 const R=436+6*Math.cos(2.6*a)
 const inner=R-(80+14*Math.sin(5*a+.5))
 const outer=R+(84+23*Math.sin(4*a+.4))
 const front=a+step*.42,back=a-step*.42
 const z=30+24*Math.cos(3.5*a+stage)
 const h=due?343+17*Math.sin(4*f+1):236+23*Math.sin(3*f-.8)
 const pale=due?16:207
 const v=clamp(Math.sin(9*a+stage)*.3+.4)
 const turn=Math.sin(a*.5+twist)*.018
 const point=(r,phase,lift=0)=>{
   const q=(r-inner)/(outer-inner)
   const [x,y]=at(phase+turn*(q-.5)*3+tilt*(q-.5)*.19,r)
   return [x+lift*(Math.cos(a)*.42+Math.sin(a)*.39),y+lift*(Math.sin(a)*.29-.52)]
 }
 const A=point(inner,back),B=point(outer,back),C=point(outer,front),D=point(inner,front)
 const E=point(inner,back,z),F=point(outer,back,z),G=point(outer,front,z),H=point(inner,front,z)
 const shine=cx.createLinearGradient(...E,...F)
 const stops=[[0,pale,89],[.025,h,74],[.085,h,43],[.23,h,56+17*v],[.48,h,67+12*v],[.68,h,46+12*v],[.88,h,64],[.98,pale,84],[1,pale,96]]
 for(const [offset,hh,l] of stops)shine.addColorStop(offset,color(hh,90,l))
 const face=cx.createLinearGradient(...A,...B)
 face.addColorStop(0,color(h,89,21))
 face.addColorStop(.19,color(h,92,42+12*v))
 face.addColorStop(.53,color(h,91,31))
 face.addColorStop(.85,color(h,94,50+10*v))
 face.addColorStop(1,color(h,95,28))
 polygon(cx,[A,B,C,D],color(h,82,20))
 polygon(cx,[D,C,G,H],face,color(h,90,32,.7),.8)
 polygon(cx,[B,C,G,F],color(h,90,38+12*v),color(h,95,71),.7)
 polygon(cx,[A,D,H,E],color(h,93,67))
 polygon(cx,[E,F,G,H],shine,color(h,92,69,.48),.65)
 cx.beginPath();cx.moveTo(...E);cx.lineTo(...F);cx.lineWidth=1.05
 cx.strokeStyle=color(pale,95,92,.87);cx.stroke()
}
function paint(canvas,stage){
 const cx=canvas.getContext('2d')
 if(!cx)return
 const w=Math.min(2600,Math.max(720,Math.round(canvas.getBoundingClientRect().width*Math.min(devicePixelRatio||1,2))))
 const h=Math.round(w*760/1200)
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
 cx.setTransform(w/1200,0,0,h/760,0,0)
 cx.clearRect(0,0,1200,760)
 cx.translate(24,40)
 cx.scale(.96,.96)
 const number=168
 for(let index=0;index<number;index++)pane(cx,stage,index+.5,number,(index+.5)/number<=stage)
 const rim=316
 cx.lineWidth=3
 for(const [begin,end,ink] of [[0,stage,'#ff748f'],[stage,1,'#83a4ff']]){
  if(begin===end)continue
  cx.beginPath();cx.arc(600,552,rim,start+sweep*begin,start+sweep*end)
  cx.strokeStyle=ink;cx.stroke()
 }
 for(let i=0;i<=50;i++){
  const angle=start+sweep*i/50
  cx.beginPath();cx.moveTo(...at(angle,rim+5));cx.lineTo(...at(angle,rim+(i%5?10:16)))
  cx.strokeStyle=i/50<=stage?'#b9657e':'#6c7dc1';cx.lineWidth=i%5?1:2;cx.stroke()
 }
 const cursor=at(start+sweep*stage,rim)
 cx.beginPath();cx.arc(...cursor,8,0,tau);cx.fillStyle='#fff';cx.fill()
}
export function meter(canvas){
 let shown=0,drawing=false,id=0
 const reduce=matchMedia('(prefers-reduced-motion: reduce)')
 const render=ratio=>{
   cancelAnimationFrame(id)
   const from=shown,to=clamp(ratio),startTime=performance.now()
   if(!drawing||reduce.matches||shown===to){shown=to;paint(canvas,shown);drawing=true;return}
   const frame=time=>{
     const part=clamp((time-startTime)/520)
     shown=from+(to-from)*(1-(1-part)**3)
     paint(canvas,shown)
     if(part<1)id=requestAnimationFrame(frame)
   }
   id=requestAnimationFrame(frame)
 }
 const obs=new ResizeObserver(()=>{if(drawing&&canvas.offsetWidth)paint(canvas,shown)})
 obs.observe(canvas)
 return render
}
