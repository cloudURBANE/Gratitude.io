/* FROSTBELL shaders. Light values are in the same units as the Cycles bakes, so baked and live light add up. */
"use strict";
const SH = BABYLON.Effect.ShadersStore;

const GLSL_COMMON = `
precision highp float;
precision highp sampler2DShadow;
#define PI 3.14159265
uniform vec3 cam; uniform float time;
uniform vec3 moonD, moonE;
uniform mat4 moonM; uniform sampler2DShadow shM;
uniform vec3 flP[2], flD[2]; uniform vec3 flE; uniform float flOn;
uniform vec4 pl[3]; uniform vec3 pc[3];
uniform vec3 skyA[6];
uniform samplerCube env;
uniform vec4 fogc;
float lum(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }
float hash(vec3 p){ p = fract(p*.3183099+.1); p *= 17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float noise(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f);
  return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z); }
vec3 cube6(vec3 a[6], vec3 n){ vec3 s=n*n; return s.x*(n.x>0.?a[0]:a[1]) + s.y*(n.y>0.?a[2]:a[3]) + s.z*(n.z>0.?a[4]:a[5]); }
vec3 fresS(vec3 f0, float c){ return f0 + (1.-f0)*pow(1.-c, 5.); }
/* GGX with Smith visibility; E is irradiance on a surface facing the light */
vec3 lit(vec3 N, vec3 V, vec3 L, vec3 alb, vec3 f0, float a, vec3 E){
  float nl = dot(N,L); if(nl<=0.) return vec3(0);
  vec3 H = normalize(L+V); float nh=max(dot(N,H),0.), nv=max(dot(N,V),.02), vh=max(dot(V,H),0.), a2=a*a;
  float d = nh*nh*(a2-1.)+1.; float D = a2/(PI*d*d);
  float G = .5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
  vec3 F = fresS(f0,vh); return (alb*(1.-F)/PI + min(D*G,60.)*F)*E*nl; }
vec3 envBRDF(vec3 f0, float r, float nv){ vec4 c0=vec4(-1.,-.0275,-.572,.022), c1=vec4(1.,.0425,1.04,-.04); vec4 q=r*c0+c1;
  float a004=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; vec2 AB=vec2(-1.04,1.04)*a004+q.zw; return f0*AB.x+AB.y; }
vec3 flood(int i, vec3 P, out vec3 L){ vec3 d=flP[i]-P; float r2=dot(d,d); L=d/sqrt(r2);
  float z=dot(-L,flD[i]); float s=clamp((z-.641)/.2154,0.,1.); return flE*(s*s*(3.-2.*s))*flOn/r2; }
float moonShadow(vec3 P, vec3 N){ vec4 q = moonM*vec4(P+N*.05,1.); vec3 c=q.xyz*.5+.5;
  if(any(lessThan(c,vec3(.002)))||any(greaterThan(c,vec3(.998)))) return 1.;
  c.z-=.0004; float s=0.; vec2 t=vec2(1./SHSIZE);
  #ifdef HQ
  for(int i=0;i<9;i++){ vec2 o=vec2(float(i%3)-1.,float(i/3)-1.); s+=texture(shM, vec3(c.xy+o*t*1.4,c.z)); } return s/9.;
  #else
  for(int i=0;i<4;i++){ vec2 o=vec2(float(i%2)-.5,float(i/2)-.5); s+=texture(shM, vec3(c.xy+o*t*1.2,c.z)); } return s*.25;
  #endif
}
vec3 fogged(vec3 c, vec3 P){ float d=length(P-cam); return mix(fogc.rgb, c, exp(-d*fogc.a)); }
`;

SH.uberVertexShader = `
precision highp float;
attribute vec3 position; attribute vec3 normal; attribute vec2 uv;
uniform mat4 world, viewProjection;
varying vec3 vP, vN; varying vec2 vU;
#ifdef ARCH
attribute vec2 uv2; attribute float snow; varying vec2 vL; varying float vS;
#endif
#ifdef SKIN
attribute vec4 matricesIndices, matricesWeights; uniform vec4 B[BONES*3]; varying vec3 vB;
vec3 xf(vec4 p){ ivec4 j=ivec4(matricesIndices)*3; vec3 r=vec3(0);
  for(int k=0;k<4;k++){ float w=matricesWeights[k]; if(w>0.){ int i=j[k]; r+=w*vec3(dot(B[i],p),dot(B[i+1],p),dot(B[i+2],p)); } } return r; }
#endif
void main(){
  vec3 p=position, n=normal;
  #ifdef SKIN
  vB=position; p=xf(vec4(position,1.)); n=xf(vec4(normal,0.));
  #endif
  vec4 w=world*vec4(p,1.); vP=w.xyz; vN=mat3(world)*n; vU=uv;
  #ifdef ARCH
  vL=uv2; vS=snow;
  #endif
  gl_Position=viewProjection*w;
  #ifdef VM
  gl_Position.z = gl_Position.z*.12 - gl_Position.w*.88;
  #endif
}`;

SH.uberFragmentShader = GLSL_COMMON + `
varying vec3 vP, vN; varying vec2 vU;
uniform vec4 cB; uniform vec3 cR; uniform vec4 emis;          /* tint+metal; rough, ao strength, bump; emissive+alpha */
#ifdef TEXD
uniform sampler2D tD;
#endif
#ifdef TEXN
uniform sampler2D tN;
#endif
#ifdef TEXR
uniform sampler2D tR;
#endif
#ifdef ARCH
varying vec2 vL; varying float vS; uniform sampler2D tL, tM; uniform vec4 gz[6];
#ifdef SNOWMIX
uniform sampler2D sD, sN, sR;
#endif
#else
uniform vec3 amb[6]; uniform vec3 vis;
#endif
#ifdef SKIN
varying vec3 vB; uniform vec4 wd[6]; uniform vec4 fxp;        /* fade, frost flash, heat glow, spare */
#endif
#ifdef BLADE
uniform sampler2D tE; uniform float heat;
#endif
mat3 frame(vec3 N, vec3 p, vec2 u){ vec3 a=dFdx(p), b=dFdy(p); vec2 c=dFdx(u), d=dFdy(u); vec3 q=cross(b,N), r=cross(N,a);
  vec3 T=q*c.x+r*d.x, S=q*c.y+r*d.y; float k=inversesqrt(max(max(dot(T,T),dot(S,S)),1e-20)); return mat3(T*k,S*k,N); }
void main(){
  vec3 V=normalize(cam-vP); vec3 N=normalize(vN); vec2 u=vU;
  #ifdef SKIN
  if(fxp.x>0.){ if(noise(vB*22.)*.8+.2*hash(vB*60.)<fxp.x) discard; }
  #endif
  if(!gl_FrontFacing) N=-N;
  vec3 gN=N; float dist=length(cam-vP);
  #ifdef TEXN
  mat3 TB=frame(N,vP,vU);
  #if defined(SNOWMIX) && defined(HQ) && defined(TEXR)
  if(dist<14.){ /* relief: march the scanned height so joints really recess */
    vec3 vt=vec3(dot(TB[0],V),dot(TB[1],V),max(dot(TB[2],V),.25)); float fd=1.-smoothstep(8.,14.,dist);
    vec2 st=vt.xy/vt.z*.022*fd/8.; float h=1.; float t=texture2D(tR,u).b; vec2 g1=dFdx(vU),g2=dFdy(vU);
    for(int i=0;i<8;i++){ if(t>=h) break; h-=.125; u-=st; t=textureGrad(tR,u,g1,g2).b; }
  }
  #endif
  vec3 nt=texture2D(tN,u).xyz*2.-1.; nt.xy*=cR.z; N=normalize(TB*nt);
  #endif
  vec4 D=vec4(1);
  #ifdef TEXD
  D=texture2D(tD,u);
  #endif
  vec3 alb=D.rgb*cB.rgb; float ro=cR.x, ao=1., ht=.5, metal=cB.a;
  #ifdef TEXR
  vec3 R3=texture2D(tR,u).rgb; ao=mix(1.,R3.r,cR.y); ro=clamp(R3.g*cR.x,.04,1.); ht=R3.b;
  #endif
  float sn=0.;
  #ifdef ARCH
  #ifdef SNOWMIX
  if(vS>.01){ float nz=.6*gN.y+.4*N.y; float k=(nz-.62)*2.2+(.55-ht)*1.1+(vS*1.5-1.35); sn=clamp(k*3.,0.,1.);
    if(sn>.003){ vec3 sd=texture2D(sD,vU).rgb, sr=texture2D(sR,vU).rgb; vec3 s3=TB*(texture2D(sN,vU).xyz*2.-1.);
      alb=mix(alb,sd,sn); ro=mix(ro,sr.g,sn); ao=mix(ao,1.,sn); metal*=1.-sn; N=normalize(mix(N,s3,sn)); } }
  #else
  sn=1.;
  #endif
  /* supercooled mist leaves clear glaze ice */
  float gl=0.; for(int i=0;i<6;i++){ if(gz[i].w>0.){ float d=length(vP.xz-gz[i].xy); gl=max(gl,gz[i].w*smoothstep(1.,.55,d/gz[i].z+.5*(noise(vP*1.7)-.5)+.25*(noise(vP*6.)-.5))); } }
  if(gl>0.){ float cr=smoothstep(.06,.0,abs(noise(vP*vec3(1.3,1.3,1.3))-.5))*.5+smoothstep(.04,.0,abs(noise(vP*3.1)-.5))*.3;
    alb=mix(alb,mix(alb*.55+vec3(.02,.05,.07),vec3(.62,.74,.8),cr),gl); ro=mix(ro,.07+.25*cr,gl); N=normalize(mix(N,gN,gl*.82)); }
  #endif
  #ifdef SKIN
  float hot=0.;
  for(int i=0;i<6;i++){ if(wd[i].w!=0.){ vec3 q=vB-wd[i].xyz; float k=abs(wd[i].w); float w=length(q)/k+.55*(noise(vB*7./k)-.5); float m=smoothstep(1.,.45,w);
      alb=mix(alb,vec3(.045,.004,.004),m*.9); ro=mix(ro,.16,m*.8); if(wd[i].w<0.) hot=max(hot,smoothstep(.7,.1,w)); } }
  alb=mix(alb,vec3(.68,.78,.86),fxp.y);
  #endif
  #ifdef BLADE
  alb*=.9+.1*D.rgb;
  #endif
  float nv=max(dot(N,V),.02);
  /* roughen where the normal varies faster than a pixel */
  vec3 dn=fwidth(N); ro=clamp(sqrt(ro*ro+min(dot(dn,dn)*.18,.16)),.045,1.);
  float a=ro*ro; vec3 f0=mix(vec3(cR.x<.1?.02:.04),alb,metal), dif=alb*(1.-metal), c=vec3(0), L;
  #ifdef ARCH
  vec3 M=texture2D(tM,vL).rgb; vec3 lm=texture2D(tL,vL).rgb; lm*=lm*LMK;
  #else
  vec3 M=vis; vec3 lm=cube6(amb,N);
  #endif
  float ms=moonShadow(vP,gN); vec3 E;
  c+=lit(N,V,moonD,dif,f0,a,moonE*M.r*ms);
  E=flood(0,vP,L); vec3 L0=L; c+=lit(N,V,L,dif,f0,a,E*M.g); vec3 E0=E*M.g;
  E=flood(1,vP,L); c+=lit(N,V,L,dif,f0,a,E*M.b);
  #ifdef THIN
  /* wing membrane: light from behind soaks through, reddened by blood */
  vec3 thr=pow(alb,vec3(.6))*vec3(1.,.50,.38); c+=thr*(max(-dot(N,moonD),0.)*moonE*M.r+max(-dot(N,L0),0.)*E0+max(-dot(N,L),0.)*E*M.b)*.17*D.a;
  #endif
  for(int i=0;i<3;i++){ vec3 d=pl[i].xyz-vP; float r2=dot(d,d), k=r2/(pl[i].w*pl[i].w); if(k<1.){ float w=1.-k*k; c+=lit(N,V,d/sqrt(r2),dif,f0,a,pc[i]*w*w/(r2+.04)); } }
  c+=dif*lm*ao;
  vec3 R=reflect(-V,N); vec3 sk=cube6(skyA,N); float occ=clamp(lum(lm)/lum(sk),0.,1.);
  vec3 br=envBRDF(f0,ro,nv); c+=br*(textureLod(env,R,min(ro*4.,4.)).rgb*occ*occ + lm*.35*ro)*mix(ao,1.,.3);
  if(sn>.4){ /* moonlit glints off loose crystals */
    vec3 g=vP*190.; vec3 id=floor(g); float h=hash(id); if(h>.985&&dist<16.){ vec3 gn=normalize(vec3(hash(id+3.)-.5,.55,hash(id+9.)-.5)); vec3 H=normalize(moonD+V);
      c+=moonE*M.r*ms*pow(max(dot(gn,H),0.),260.)*14.*(1.-dist/16.)*sn; } }
  #ifdef GLASS
  /* leaded diamond panes, each a slightly different old glass, with the room falling off behind */
  { vec3 h=normalize(cross(vec3(0,1,0),gN)); vec2 g=vec2(dot(vP,h),vP.y)*4.2; vec2 q=vec2(g.x+g.y*.72,g.x-g.y*.72); vec2 id=floor(q), f=abs(fract(q)-.5); vec2 fw=fwidth(q); float ld=1.-(1.-smoothstep(.5-.045-fw.x,.5-.045+fw.x*.3,f.x)*clamp(.3/max(fw.x,.01),0.,1.))*(1.-smoothstep(.5-.045-fw.y,.5-.045+fw.y*.3,f.y)*clamp(.3/max(fw.y,.01),0.,1.));
    float k=hash(vec3(id,3.)), rm=noise(vec3(vP.x*.55+V.x*1.4,vP.y*.5+V.y*1.4,vP.z*.55+V.z*1.4)); vec3 e=emis.rgb*mix(.22,1.25,rm*rm)*(.55+.75*k); e*=mix(vec3(1),k>.86?vec3(1.,.42,.2):k<.09?vec3(.55,1.,.75):vec3(1),.7); c+=e*(1.-.93*ld); }
  #else
  c+=emis.rgb;
  #endif
  #ifdef BLADE
  float he=texture2D(tE,vU).r*heat; c+=(vec3(1.,.16,.018)*he*1.7+vec3(1.,.36,.07)*he*he*1.9)*(.93+.07*noise(vP*30.+time*7.));
  #endif
  #ifdef SKIN
  c+=vec3(1.,.2,.03)*hot*fxp.z*5.;
  #endif
  float al=emis.a;
  #ifdef CLEAR
  al=clamp(al+pow(1.-nv,3.)*.7+lum(c)*.8,0.,1.);
  #endif
  gl_FragColor=vec4(fogged(c,vP),al);
}`;

SH.depthVertexShader = `
precision highp float; attribute vec3 position; uniform mat4 world, lvp;
#ifdef SKIN
attribute vec4 matricesIndices, matricesWeights; uniform vec4 B[BONES*3];
#endif
void main(){ vec3 p=position;
  #ifdef SKIN
  ivec4 j=ivec4(matricesIndices)*3; vec3 r=vec3(0); vec4 q=vec4(position,1.);
  for(int k=0;k<4;k++){ float w=matricesWeights[k]; int i=j[k]; r+=w*vec3(dot(B[i],q),dot(B[i+1],q),dot(B[i+2],q)); } p=r;
  #endif
  gl_Position=lvp*(world*vec4(p,1.)); }`;
SH.depthFragmentShader = `precision highp float; void main(){ gl_FragColor=vec4(1.); }`;

SH.skyVertexShader = `precision highp float; attribute vec3 position; uniform mat4 viewProjection; uniform vec3 cam; varying vec3 d;
void main(){ d=position; gl_Position=viewProjection*vec4(cam+position*200.,1.); gl_Position.z=gl_Position.w*.99999; }`;
SH.skyFragmentShader = `precision highp float; varying vec3 d; uniform sampler2D tS; uniform float haze;
void main(){ vec3 n=normalize(d); float a=atan(n.z,n.x)/6.2831853; vec2 u=vec2(fract(a),.5+asin(clamp(n.y,-1.,1.))/3.14159265);
  float fa=fract(a+.5)-.5; vec2 gx=vec2(min(fwidth(fract(a)),fwidth(fa)),fwidth(u.y)); vec3 c=textureGrad(tS,u,vec2(gx.x,0.),vec2(0.,gx.y)).rgb; c=c*c*4.;
  float h=exp(-abs(n.y)*7.)*haze; c=mix(c,vec3(.075,.105,.155),h); gl_FragColor=vec4(c,1.); }`;

/* falling snow: a box of flakes that wraps around the camera, lit by the floods it drifts through */
SH.flakeVertexShader = GLSL_COMMON.replace('uniform samplerCube env;','').replace('uniform mat4 moonM; uniform sampler2DShadow shM;','').replace(/float moonShadow[\s\S]*?\n}\n/, '') + `
attribute vec3 position; attribute vec4 rnd; uniform mat4 viewProjection, view; uniform vec4 wind; varying vec2 q; varying vec4 col;
void main(){ vec3 bx=vec3(26.,18.,26.); vec3 p=rnd.xyz*bx+wind.xyz*(.7+.6*rnd.w)+vec3(sin(time*(.7+rnd.w)+rnd.x*40.),0.,cos(time*(.6+rnd.y)+rnd.z*40.))*.45;
  p=cam+mod(p-cam+bx*.5,bx)-bx*.5; float dd=length(p-cam); float s=(.006+.013*rnd.w*rnd.w)*(1.+dd*.05);
  vec3 R=vec3(view[0][0],view[1][0],view[2][0]), U=vec3(view[0][1],view[1][1],view[2][1]);
  vec3 vel=normalize(wind.xyz*0.+vec3(wind.w*.6,-1.,wind.w*.25)); vec3 S=normalize(vel-dot(vel,normalize(p-cam))*normalize(p-cam)); vec3 X=normalize(cross(S,p-cam));
  vec3 w=p+(X*position.x+S*position.y*(1.+1.1*abs(wind.w)*rnd.x))*s; q=position.xy; vec3 L,E=flood(0,p,L)+flood(1,p,L);
  col=vec4(cube6(skyA,vec3(0,1,0))*.9+moonE*.12+E*.10+pc[0]*.10/(dot(pl[0].xyz-p,pl[0].xyz-p)+.3), smoothstep(13.,8.,dd)*smoothstep(.25,.9,dd)*.8); gl_Position=viewProjection*vec4(w,1.); }`;
SH.flakeFragmentShader = `precision highp float; varying vec2 q; varying vec4 col; void main(){ float a=smoothstep(1.,.15,length(q)); gl_FragColor=vec4(col.rgb*a*col.a,a*col.a); }`;

/* soft particles: breath vapour, powder, sparks */
SH.puffVertexShader = `precision highp float; attribute vec3 position; attribute vec4 pcol, ppar; uniform mat4 viewProjection, view; varying vec2 q; varying vec4 col; varying vec2 k; varying vec3 vP;
void main(){ vec3 R=vec3(view[0][0],view[1][0],view[2][0]), U=vec3(view[0][1],view[1][1],view[2][1]); vec2 c=ppar.xy; q=c; float s=sin(ppar.w), o=cos(ppar.w); vec2 r=vec2(c.x*o-c.y*s,c.x*s+c.y*o)*abs(ppar.z);
  col=pcol; k=vec2(ppar.w,sign(ppar.z)); vP=position; gl_Position=viewProjection*vec4(position+R*r.x+U*r.y,1.); }`;
SH.puffFragmentShader = `precision highp float; varying vec2 q; varying vec4 col; varying vec2 k; varying vec3 vP; uniform sampler2D tP;
void main(){ float r=length(q); float a=smoothstep(1.,.1,r); if(k.y>0.){ float n=texture2D(tP,q*.32+vec2(k.x*.37,k.x*.71)).r; a*=smoothstep(.30,.95,n+a*.38); } else a*=a;
  a*=abs(col.a); gl_FragColor=vec4(col.rgb*a, col.a<0.?0.:a); }`;

/* flood beams */
SH.beamVertexShader = `precision highp float; attribute vec3 position, normal; attribute vec2 uv; uniform mat4 world, viewProjection; varying vec3 vP, vN; varying vec2 vU; void main(){ vec4 w=world*vec4(position,1.); vP=w.xyz; vN=mat3(world)*normal; vU=uv; gl_Position=viewProjection*w; }`;
SH.beamFragmentShader = `precision highp float; varying vec3 vP, vN; varying vec2 vU; uniform vec3 cam; uniform float time, flOn; uniform vec3 src; uniform sampler2D tP;
void main(){ vec3 V=normalize(cam-vP); float e=pow(abs(dot(normalize(vN),V)),3.); float d=length(vP-src); float n=texture2D(tP,vP.xz*.05+vec2(time*.02,vP.y*.06-time*.012)).r; float f=e*(.35+1.1*n)*exp(-d*.17)*smoothstep(17.,8.,d);
  gl_FragColor=vec4(vec3(1.,.86,.68)*f*.17*flOn*smoothstep(.5,3.,length(cam-vP)),0.); }`;

/* shockwave ring and grapple wire */
SH.ringVertexShader = SH.beamVertexShader;
SH.ringFragmentShader = `precision highp float; varying vec3 vP; varying vec3 vN; varying vec2 vU; uniform vec4 ring; uniform sampler2D tP; void main(){ float d=length(vP.xz-ring.xy); float w=(d-ring.z)/2.6; float n=texture2D(tP,vP.xz*.13).r; float a=smoothstep(-1.,0.,w)*smoothstep(.35,0.,w)*(.4+n)*ring.w; gl_FragColor=vec4(vec3(.5,.6,.72)*a,a*.8); }`;

/* ---- post ---- */
const TAPS = `vec3 tent(sampler2D t, vec2 u, vec2 p){ return (texture2D(t,u).rgb*4.+(texture2D(t,u+vec2(p.x,0.)).rgb+texture2D(t,u-vec2(p.x,0.)).rgb+texture2D(t,u+vec2(0.,p.y)).rgb+texture2D(t,u-vec2(0.,p.y)).rgb)*2.+texture2D(t,u+p).rgb+texture2D(t,u-p).rgb+texture2D(t,u+vec2(p.x,-p.y)).rgb+texture2D(t,u+vec2(-p.x,p.y)).rgb)/16.; }`;
SH.downFragmentShader = `precision highp float; varying vec2 vUV; uniform sampler2D textureSampler; uniform vec2 px; uniform float first; ` + TAPS + `
void main(){ vec3 c; if(first>.5){ vec3 s=vec3(0); float w=0.; for(int i=0;i<4;i++){ vec2 o=vec2(float(i%2)-.5,float(i/2)-.5)*px*2.; vec3 q=min(texture2D(textureSampler,vUV+o).rgb,vec3(40.)); float k=1./(1.+max(q.r,max(q.g,q.b))); s+=q*k; w+=k; } c=s/w; if(!(c.r>=0.)) c=vec3(0); }
  else c=tent(textureSampler,vUV,px); gl_FragColor=vec4(c,1.); }`;
SH.finalFragmentShader = `precision highp float; varying vec2 vUV; uniform sampler2D textureSampler, s0, b1, b2, b3, b4, b5; uniform vec2 px; uniform float expo, time, cold, hurt, dim, blur, asp; ` + TAPS + `
vec3 agx(vec3 v){ const mat3 M=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  v=M*v; v=clamp((log2(max(v,1e-10))+12.47393)/16.5,0.,1.); vec3 x2=v*v, x4=x2*x2; v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
  float l=dot(v,vec3(.2126,.7152,.0722)); v=pow(max(v,0.),vec3(1.16)); l=dot(v,vec3(.2126,.7152,.0722)); v=l+1.18*(v-l);
  const mat3 I=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116); return clamp(I*v,0.,1.); }
float h2(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
void main(){ vec2 u=vUV, c=u-.5; float r=length(c*vec2(asp,1.))/length(vec2(asp,1.)*.5);
  float fr=0.; if(cold>.01){ float n=n2(u*vec2(asp,1.)*9.)*.5+n2(u*vec2(asp,1.)*27.)*.3+n2(u*vec2(asp,1.)*90.)*.2; float ridge=1.-abs(n2(u*vec2(asp,1.)*38.)-.5)*2.; fr=smoothstep(1.25-cold*.75,1.55-cold*.55,r+n*.55+ridge*.12); u+=(vec2(n,ridge)-.5)*fr*.022; }
  vec3 k; vec2 ca=c*r*r*.0035; k=vec3(texture2D(s0,u-ca).r,texture2D(s0,u).g,texture2D(s0,u+ca).b);
  if(blur>.01){ for(int i=1;i<6;i++) k+=texture2D(s0,u-c*blur*.022*float(i)).rgb; k/=6.; }
  vec3 b=tent(b1,u,px)*.10+tent(b2,u,px*2.)*.16+tent(b3,u,px*4.)*.24+tent(b4,u,px*8.)*.28+tent(b5,u,px*16.)*.22; k=mix(k,b,.115);
  k*=expo*(1.-.42*r*r*r); k=mix(k,(b*expo+.05)*vec3(.8,.95,1.1)+.12*fr,fr*.72);
  k*=1.-dim; k=mix(k,vec3(dot(k,vec3(.3,.6,.1)))*vec3(1.1,.55,.5),hurt*(.25+.75*smoothstep(.4,1.1,r)));
  k=agx(k); k=pow(k,vec3(1.)); float g=h2(gl_FragCoord.xy+fract(time*7.3)*91.)+h2(gl_FragCoord.xy*1.3+fract(time*3.1)*57.)-1.; k+=g*.022*(1.-k*.7); gl_FragColor=vec4(k,1.); }`;
