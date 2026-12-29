export const VS = `#version 300 es
out vec2 uv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=p; gl_Position=vec4(p*2.-1.,0,1);} `;

// 10-bit planes -> linear light
export const UNPACK = `#version 300 es
precision highp float; precision highp usampler2D; uniform usampler2D Y,U,V; uniform float scale; uniform vec2 lg; uniform int plain; out vec4 o;
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec3 c=vec3(texelFetch(Y,p,0).r,texelFetch(U,p,0).r,texelFetch(V,p,0).r)/1023.;
 if(plain==1){o=vec4(c,1);return;}
 c.yz-=.5; float r=c.x+1.5748*c.z,b=c.x+1.8556*c.y,g=(c.x-.2126*r-.0722*b)/.7152;
 o=vec4((exp2(clamp(vec3(r,g,b),0.,1.)*lg.y)-1.)*scale/lg.x,1);} `;

export const PROBE = `#version 300 es
precision highp float; precision highp sampler2DArray; in vec2 uv; uniform sampler2DArray L; uniform vec3 W[6]; out vec4 o;
void main(){ vec3 c=vec3(0.); for(int i=0;i<6;i++) c+=W[i]*texture(L,vec3(uv,i)).rgb; o=vec4(min(c,vec3(60.)),1);} `;

const HEAD = `#version 300 es
precision highp float; precision highp sampler2DArray; precision highp int;
in vec2 uv; out vec4 o;
uniform sampler2DArray L, F; uniform sampler2D art, relief, probe;
uniform vec4 crop, rect; uniform vec2 texSize; uniform float cubic;
uniform vec3 W[6]; uniform mat3 camR; uniform vec3 camP; uniform vec2 lens, shift; uniform float aspect;
uniform vec4 wall; uniform vec3 suns[3];
uniform float hasArt; uniform vec2 C, H; uniform vec4 fr; /* face, depth, gap, mat */ uniform vec4 cv; /* canvas depth, recess, edge mode, glass */
uniform vec4 fcol; /* rgb, metal */ uniform vec4 fmt; /* rough, wood, profile, on */ uniform vec3 surf; /* relief m, rough, tesserae */ uniform vec3 matCol;
uniform vec3 outDay, outNight, skyCol; uniform float desat, rain, skyMix; uniform int nWin; uniform vec3 wP[4], wU[4], wV[4]; uniform float wOpen[4]; uniform vec2 px, jit; uniform float weight;

vec3 e[6]; vec2 rd[6]; float dirf[3];
float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y);}
float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),f.x),f.y);}
vec4 tex(int i, vec2 t){ // Catmull-Rom when enlarging, bilinear otherwise
 if(cubic<.5) return textureLod(L,vec3(t,i),0.);
 vec2 s=t*texSize, c=floor(s-.5)+.5, f=s-c; vec2 w0=f*(-.5+f*(1.-.5*f)), w1=1.+f*f*(-2.5+1.5*f), w2=f*(.5+f*(2.-1.5*f)), w3=f*f*(-.5+.5*f), w12=w1+w2;
 vec2 a=(c-1.)/texSize, b=(c+2.)/texSize, m=(c+w2/w12)/texSize;
 vec4 r=textureLod(L,vec3(m,i),0.)*w12.x*w12.y+textureLod(L,vec3(m.x,a.y,i),0.)*w12.x*w0.y+textureLod(L,vec3(a.x,m.y,i),0.)*w0.x*w12.y+textureLod(L,vec3(b.x,m.y,i),0.)*w3.x*w12.y+textureLod(L,vec3(m.x,b.y,i),0.)*w12.x*w3.y;
 float n=w12.x*w12.y+w12.x*w0.y+w0.x*w12.y+w3.x*w12.y+w12.x*w3.y; return max(r/n,0.);}
float box(vec2 p, vec2 h, float s){ vec2 d=smoothstep(-h-s,-h+s,p)*(1.-smoothstep(h-s,h+s,p)); return d.x*d.y;}
vec3 ray(vec2 p){ return camR*vec3((p.x-.5+shift.x)*lens.x,((.5-p.y)/aspect+shift.y)*lens.x,-1.);}
void light(vec2 q){ vec2 t=vec2((q.x-wall.x)/(wall.y-wall.x),(wall.w-q.y)/(wall.w-wall.z)); t=clamp(t,.002,.998);
 for(int i=0;i<6;i++){ e[i]=textureLod(F,vec3(t,i*2),0.).rgb*W[i]; rd[i]=(textureLod(F,vec3(i>3?clamp(t+jit*vec2(.12/(wall.y-wall.x),.12/(wall.w-wall.z)),.002,.998):t,i*2+1),0.).rg-.5)*8.; }
 for(int i=0;i<3;i++){ vec3 s=suns[i]; if(s.y>-.02){dirf[i]=0.;continue;} vec2 r=s.xz/-s.y; dirf[i]=1.-smoothstep(.12,.55,length(clamp(r,-3.9,3.9)-rd[i])/max(length(r),.35));} }
// how much of layer i reaches a point lying "deep" behind an opening of half size h
float inside(int i, vec2 q, vec2 h, float deep){ float a=box(q+clamp(rd[i],-2.,2.)*deep,h,deep*.9+.0008); a=mix(.35,1.,a);
 if(i<3&&dirf[i]>0.){ vec2 r=suns[i].xz/-suns[i].y; a=mix(a,box(q+r*deep,h,deep*.03+.0006),dirf[i]); } return a;}
// shadow of the hung object on the wall
float shadowOf(int i, vec2 q, vec2 h, float d){ vec2 r=clamp(rd[i],-2.5,2.5); float a=0.;
 for(int k=1;k<=4;k++){ float s=d*float(k)*.25; a=max(a,box(q+r*s,h,s*.85+.002)); } float len=length(r); a*=.30+.45*clamp(len,0.,1.);
 vec2 x=max(abs(q)-h,0.); a=max(a,.55*exp(-length(x)/(d*.45+.001)));
 if(i<3&&dirf[i]>0.){ vec2 rs=suns[i].xz/-suns[i].y; float b=0.; for(int k=1;k<=10;k++){ float s=d*float(k)*.1; b=max(b,box(q+rs*s,h,s*.022*length(vec3(rs,1.))+.0009)); } a=mix(a,b*.97,dirf[i]*.92+.0); } return 1.-a;}
`;
export const ROOM = HEAD + `// rain on the panes: returns refraction offset, z = highlight, w = wetness
vec4 drops(vec3 d){ vec4 r=vec4(0.); for(int i=0;i<nWin;i++){ vec3 n=cross(wU[i],wV[i]); float t=dot(wP[i]-camP,n)/dot(d,n); if(t<0.) continue; vec3 h=camP+d*t-wP[i]; vec2 m=vec2(dot(h,wU[i])/length(wU[i]),dot(h,wV[i])/length(wV[i])); vec2 z=vec2(length(wU[i]),length(wV[i]));
  if(m.x<-.02||m.y<-.02||m.x>z.x+.02||m.y>z.y+.02) continue; r.w=1.; if(wOpen[i]>.5) return r;
  for(int k=0;k<3;k++){ float g=k==0?.034:k==1?.019:.0095; vec2 c=m/g+float(k)*17.3, id=floor(c), f=fract(c)-.5; float a=hash(id+3.1*float(k)); if(a>.62) continue; vec2 of=(vec2(hash(id+1.7),hash(id+9.2))-.5)*.5; float rad=.10+.26*hash(id+5.5); vec2 q=(f-of)*vec2(1.,.82-.2*a); float l=length(q)/rad; if(l<1.){ r.xy=-q/rad*l*(k==0?.05:.03); r.z=smoothstep(.55,.2,length(q/rad-vec2(-.35,.4)))*.8-smoothstep(.7,1.,l)*.45; return r; } }
  float cx=floor(m.x/.075); float w=(hash(vec2(cx,4.))-.5)*.05+.008*sin(m.y*21.+cx)+.004*sin(m.y*57.+cx*3.); float dx=m.x-(cx+.5)*.075-w; if(hash(vec2(cx,8.))>.55&&abs(dx)<.0035&&m.y<z.y*hash(vec2(cx,2.))+.4){ r.x=-dx*6.; r.z=.12; }
  return r; } return r; }
void main(){
 vec2 P=crop.xy+vec2(uv.x,1.-uv.y)*crop.zw, t=(P-rect.xy)/rect.zw;
 vec3 mk=tex(6,t).rgb; vec3 rv=ray(P), d=normalize(rv); vec3 c[6]; for(int i=0;i<6;i++) c[i]=tex(i,t).rgb*W[i];
 float m=clamp(mk.x,0.,1.);
 if(hasArt>.5&&m>.004&&d.y>.001){
  vec2 O=H+fr.z+fr.w+(fmt.w>.5?fr.x:0.); float D=fmt.w>.5?fr.y:cv.x; vec2 w=camP.xz+rv.xz*(-camP.y/rv.y), q=w-C; 
  if(all(lessThan(abs(q),O+.5+D*4.))){ light(w); for(int i=0;i<6;i++) c[i]*=mix(1.,shadowOf(i,q,O,D),m); } }
 vec3 base=vec3(0.); for(int i=0;i<6;i++) base+=c[i];
 float g=clamp(mk.y,0.,1.); if(g>.003){ vec2 tt=t; vec4 w=vec4(0.); if(rain>.5){ w=drops(d); tt=clamp(t+w.xy/rect.zw,.001,.999);} 
  vec3 dd=ray(rect.xy+tt*rect.zw); float sk=tex(6,tt).z, el=normalize(dd).z; vec3 dy=tex(7,tt).rgb, nt=tex(8,tt).rgb; dy=mix(dy,vec3(dot(dy,vec3(.2126,.7152,.0722)))*vec3(.95,1.,1.06),desat);
  vec3 x=dy*outDay+nt*outNight; vec3 sc=skyCol*mix(1.15,.75,clamp(el*2.2,0.,1.)); x=mix(x,sc,sk*skyMix);
  if(rain>.5){ float hz=.16; x=mix(x,skyCol*.75,hz*(1.-min(outNight.r*3.,1.))); x*=1.+w.z; }
  base+=g*x; }
 o=vec4(min(base,vec3(200.)),m); }`;
// the hung piece: one jittered sample per draw, accumulated
export const OBJ = HEAD + `vec3 env(vec3 d, float r){ d=normalize(d); vec2 t=vec2(.5+atan(-d.x,-d.y)/6.2831853,acos(clamp(d.z,-1.,1.))/3.1415927); float l=sqrt(r)*7.5; return textureLod(probe,t+jit*3.*exp2(l)/vec2(512.,256.),l).rgb;}
struct S{vec3 alb,n;float rough,metal,ao;vec2 q,open;float deep;float glass;};
void frameMat(inout S s, float along, float across){ s.metal=fcol.a; s.rough=fmt.x; s.alb=fcol.rgb;
 if(fmt.y>0.){ float g=noise(vec2(along*5.,across*260.))*.6+noise(vec2(along*17.,across*900.))*.4; float b=noise(vec2(along*1.3,across*40.)); s.alb*=mix(1.,.62+.55*g+.22*b,fmt.y); s.rough+=.12*(g-.5);} 
 else if(fmt.z>1.5){ float g=noise(vec2(along,across)*90.); s.alb*=.82+.3*g; s.rough+=.18*(g-.5);} }
bool hit(vec3 ro, vec3 rdv, out S s){
 vec2 op=H+fr.z+fr.w, O=op+(fmt.w>.5?fr.x:0.); float D=fmt.w>.5?fr.y:cv.x; s.alb=vec3(0.);s.n=vec3(0.,-1.,0.);s.q=vec2(0.);s.ao=1.;s.metal=0.;s.deep=0.;s.open=O;s.glass=0.;s.rough=.6;
 float t=(-D-ro.y)/rdv.y; vec3 p=ro+rdv*t; vec2 q=p.xz-C;
 if(abs(q.x)<O.x&&abs(q.y)<O.y){
  if(fmt.w>.5&&(abs(q.x)>op.x||abs(q.y)>op.y)){ // frame face
   vec2 d=O-abs(q); bool vert=d.x<d.y; float a=vert?d.x:d.y, k=clamp(a/fr.x,0.,1.); vec2 ax=vert?vec2(sign(q.x),0.):vec2(0.,sign(q.y));
   float rr=clamp(.0016/fr.x,.02,.3), sl=(1.-smoothstep(0.,rr,k))*1.1-(smoothstep(1.-rr,1.,k))*1.1;
   if(fmt.z>.5&&fmt.z<1.5) sl+=-.35; // chamfer inward
   if(fmt.z>1.5){ sl+=k<.18?1.2*cos(k/.18*3.14159):k<.62?-1.0*sin((k-.18)/.44*3.14159)+.35:k<.74?1.1*cos((k-.62)/.12*3.14159):k<.9?-.45:1.*cos((k-.9)/.1*3.14159);
     float al=vert?q.y:q.x; float orn=smoothstep(.18,.3,k)*(1.-smoothstep(.5,.62,k)); sl+=orn*.7*(noise(vec2(al*70.,k*9.))-.5); s.n.x=orn*.6*(noise(vec2(al*85.+9.,k*7.))-.5); s.ao=.82+.18*smoothstep(-.6,.4,sl);} else s.n.x=0.;
   float tw=s.n.x; s.n=normalize(vec3(ax.x*sl+(vert?0.:tw),-1.,ax.y*sl+(vert?tw:0.))); s.q=q; frameMat(s,vert?q.y:q.x+7.,a); s.ao*=1.-.45*(1.-smoothstep(0.,.0007,abs(d.x-d.y))); return true; }
  if(fmt.w<.5){ s.q=q; s.alb=vec3(-1.); s.n=vec3(0.,-1.,0.); return true; }
  float deep=cv.y; float t2=(-(D-deep)-ro.y)/rdv.y; vec3 p2=ro+rdv*t2; vec2 q2=p2.xz-C; s.open=op;
  if(abs(q2.x)<op.x&&abs(q2.y)<op.y){ s.q=q2; s.deep=deep; s.n=vec3(0.,-1.,0.); s.glass=cv.w;
   if(abs(q2.x)<H.x&&abs(q2.y)<H.y){ s.alb=vec3(-1.); return true; }
   if(fr.w>0.){ vec2 b=abs(q2)-H; float m=max(b.x,b.y); s.alb=matCol; s.rough=.95; if(m<.0022){ s.alb=vec3(.9); vec2 ax=b.x>b.y?vec2(-sign(q2.x),0.):vec2(0.,-sign(q2.y)); s.n=normalize(vec3(ax.x,-1.,ax.y)); } return true; }
   s.alb=vec3(.02); s.rough=.9; s.ao=.35; return true; }
  // inner wall of the frame
  vec2 dq=q2-q; vec2 k=(op*sign(dq)-q)/dq; bool vx=k.x<k.y; s.n=vx?vec3(-sign(dq.x),0.,0.):vec3(0.,0.,-sign(dq.y)); s.q=q+dq*min(k.x,k.y); s.deep=deep*.5; frameMat(s,vx?s.q.y:s.q.x,min(k.x,k.y)*.02); s.ao=.6; return true; }
 // outer sides
 vec3 sd=sign(ro-vec3(C.x,0.,C.y)); float tx=(C.x+sd.x*O.x-ro.x)/rdv.x; vec3 a=ro+rdv*tx; 
 if(tx>0.&&abs(ro.x-C.x)>O.x&&a.y>-D&&a.y<0.&&abs(a.z-C.y)<O.y){ s.n=vec3(sd.x,0.,0.); s.q=a.xz-C; s.ao=mix(.55,1.,clamp(-a.y/D,0.,1.)); if(fmt.w>.5) frameMat(s,s.q.y,-a.y); else { s.alb=vec3(-2.,-a.y,0.); s.rough=.8; } return true; }
 float tz=(C.y+sd.z*O.y-ro.z)/rdv.z; a=ro+rdv*tz;
 if(tz>0.&&abs(ro.z-C.y)>O.y&&a.y>-D&&a.y<0.&&abs(a.x-C.x)<O.x){ s.n=vec3(0.,0.,sd.z); s.q=a.xz-C; s.ao=mix(.55,1.,clamp(-a.y/D,0.,1.)); if(fmt.w>.5) frameMat(s,s.q.x,-a.y); else { s.alb=vec3(-3.,-a.y,0.); s.rough=.8; } return true; }
 return false; }
vec2 gx, gy; // art uv footprint
vec4 artTex(vec2 t){ return textureGrad(art,t,gx,gy);} 
float hgt(vec2 t){ return textureGrad(relief,t,gx,gy).r; }
vec3 shade(S s, vec3 v){
 vec2 t=vec2(s.q.x/H.x*.5+.5,.5-s.q.y/H.y*.5); bool isArt=s.alb.r==-1.; float gl=0.;
 if(s.alb.r<-1.5){ // canvas edge
  float dep=s.alb.g; vec2 t2=t; if(s.alb.r<-2.5) t2.y=s.n.z>0.?dep/(2.*H.y):1.-dep/(2.*H.y); else t2.x=s.n.x>0.?1.-dep/(2.*H.x):dep/(2.*H.x);
  s.alb=cv.z<.5?artTex(clamp(t2,.001,.999)).rgb*.92:cv.z<1.5?vec3(.80,.78,.74):vec3(.34,.32,.30)*(.8+.4*noise(s.q*400.)); }
 else if(isArt){ s.alb=artTex(t).rgb*.965; s.rough=surf.y;
  if(surf.x>0.){ vec2 px=max(vec2(1.)/vec2(textureSize(relief,0)),vec2(length(vec2(gx.x,gy.x)),length(vec2(gx.y,gy.y)))*.75);
   float dx=(hgt(t+vec2(px.x,0.))-hgt(t-vec2(px.x,0.)))/(px.x*4.*H.x), dz=-(hgt(t+vec2(0.,px.y))-hgt(t-vec2(0.,px.y)))/(px.y*4.*H.y);
   vec2 sl=clamp(vec2(dx,dz)*surf.x,-1.6,1.6); if(surf.z>0.){ float g=hgt(t); sl+=(vec2(noise(s.q*95.),noise(s.q*95.+31.))-.5)*.16*surf.z; s.rough=mix(.85,s.rough,smoothstep(.25,.5,g)); s.ao*=mix(.62,1.,smoothstep(.1,.5,g)); }
   s.n=normalize(vec3(-sl.x,-1.,-sl.y)); } }
 vec3 dif=vec3(0.), sp=vec3(0.); vec3 f0=mix(vec3(.04),s.alb,s.metal); float nv=max(dot(s.n,v),.02); float a2=pow(max(s.rough,.09),4.);
 float side=abs(s.n.y)<.1?1.:0.;
 for(int i=0;i<6;i++){ float f=-s.n.y+dot(clamp(rd[i],-3.,3.),s.n.xz); f=max(f,.10+.12*side); float vis=s.deep>0.?inside(i,s.q,s.open,s.deep):1.; vec3 E=e[i]*vis; dif+=E*f;
  float dn=i<3?dirf[i]:i==5?.8:i==4?.35:0.; if(dn>0.){ vec3 l=i<3?suns[i]:normalize(vec3(rd[i].x,-1.,rd[i].y)); vec3 h=normalize(l+v); float nh=max(dot(s.n,h),0.),nl=max(dot(s.n,l),0.); float b=nh*nh*(a2-1.)+1.;
   vec3 Fr=f0+(1.-f0)*pow(1.-max(dot(h,v),0.),5.); sp+=E*dn*nl/max(-l.y,.15)*Fr*min(a2/(b*b),60.)/(4.*max(nv,nl)+.05); } }
 vec3 R=reflect(-v,s.n); vec3 Fe=f0+(max(vec3(1.-s.rough),f0)-f0)*pow(1.-nv,5.); vec3 ev=env(R,s.rough)*Fe*(s.metal>.5?1.:1.-.55*s.rough);
 vec3 c=s.alb*(1.-s.metal)*dif*s.ao+(sp+ev*mix(1.,.6,s.deep>0.?1.:0.))*s.ao;
 if(s.glass>0.){ float c0=max(-(-v).y*-1.,0.); c0=clamp(v.y*-1.,0.,1.); float F=.04+.96*pow(1.-c0,5.); c=c*(1.-F*1.6)+env(reflect(-v,vec3(0.,-1.,0.)),.05)*F*s.glass; }
 return c; }
void main(){
 o=vec4(0.); vec2 P=crop.xy+vec2(uv.x,1.-uv.y)*crop.zw; vec3 rv=ray(P); if(rv.y<.0001) return;
 vec3 r1=ray(P+vec2(px.x,0.)), r2=ray(P+vec2(0.,px.y)); float dp=(fmt.w>.5?-fr.y+cv.y:-cv.x)-camP.y;
 vec2 a0=rv.xz*(dp/rv.y), a1=r1.xz*(dp/r1.y), a2=r2.xz*(dp/r2.y);
 gx=(a1-a0)/(2.*H)*.3; gy=(a2-a0)/(2.*H)*.3; gx.y=-gx.y; gy.y=-gy.y;
 vec3 rr=ray(P+jit*px); S h; if(!hit(camP,rr,h)) return; light(C+h.q); o=vec4(min(shade(h,-normalize(rr)),vec3(24.)),1.)*weight; }`;
export const COMP = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D A, B; out vec4 o;
void main(){ vec4 a=texture(A,uv), b=texture(B,uv); o=vec4(a.rgb*(1.-b.a*a.a)+b.rgb*a.a,1);} `;

export const DOWN = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D T; uniform vec2 px; uniform float first; out vec4 o;
void main(){ vec3 c=vec3(0.); for(int i=0;i<4;i++) for(int j=0;j<4;j++){ vec3 x=texture(T,uv+(vec2(i,j)-1.5)*px).rgb; if(first>.5){ float m=max(x.r,max(x.g,x.b)); x*=min(max(m-.85,0.),6.)/max(m,.0001); x=mix(x,vec3(dot(x,vec3(.2126,.7152,.0722))),.35); } c+=x; } o=vec4(c/16.,1);} `;
export const BLUR = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D T; uniform vec2 px; out vec4 o;
void main(){ vec3 c=vec3(0.); float n=0.; for(int i=-14;i<=14;i++){ float w=exp(-float(i*i)/70.)+.25*exp(-abs(float(i))/7.); c+=w*texture(T,uv+px*float(i)).rgb; n+=w;} o=vec4(c/n,1);} `;
export const FINAL = `#version 300 es
precision highp float; in vec2 uv; uniform sampler2D T, B; uniform vec4 part; /* where this strip sits in the whole picture */ uniform float bloom, grain, seed; uniform vec2 res; out vec4 o;
float h(vec2 p){ p=fract(p*vec2(443.897,441.423)); p+=dot(p,p.yx+19.19); return fract((p.x+p.y)*p.x);} 
void main(){ vec2 g=part.xy+vec2(uv.x,1.-uv.y)*part.zw; vec3 c=texture(T,uv).rgb; if(bloom>0.) c+=texture(B,vec2(g.x,1.-g.y)).rgb*bloom;
 vec2 v=(g-.5)*2.; c*=1.-.075*dot(v,v); c=max(c,0.);
 float a=.60,p=max(c.r,max(c.g,c.b)),d=1.-a,n=p>a?1.-d*d/(p+d-a):p; c*=n/max(p,1e-6); float k=1./(.20*(p-n)+1.); c=c*k+n*(1.-k);
 c=mix(c*12.92,1.055*pow(max(c,1e-8),vec3(1./2.4))-.055,step(.0031308,c));
 vec2 f=floor(g*res)+seed; float r=h(f)+h(f+17.3)-1.; c+=r*grain*(1.-.6*dot(c,vec3(.333)))+(h(f+5.1)-.5)/255.; o=vec4(c,1);} `;
