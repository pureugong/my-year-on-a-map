// The pencil look, as a WebGL2 fragment shader. It first drew a hand-drawn game by the same author.
const POST = `#version 300 es
precision highp float;
uniform sampler2D tA,tB;
uniform vec2 uRes,uPan;
uniform float uPx,uSeed,uInv,uDim;
uniform vec3 uPA,uIN,uRE,uC[4],uP0,uI0,uR0,uC0[4];
uniform vec2 uAt;
uniform float uW;
out vec4 o;
float h1(vec2 p) {
  vec3 q=fract(vec3(p.xyx)*.1031);
  q+=dot(q,q.yzx+33.33);
  return fract((q.x+q.y)*q.z);
}
float vn(vec2 p) {
  vec2 i=floor(p),f=fract(p);
  f=f*f*(3.-2.*f);
  return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);
}
float h3(vec3 p) {
  p=fract(p*.1031);
  p+=dot(p,p.zyx+31.32);
  return fract((p.x+p.y)*p.z);
}
float vn3(vec3 p) {
  vec3 i=floor(p),f=fract(p);
  f=f*f*(3.-2.*f);
  return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);
}
vec2 wob(vec2 p,float s,float a) {
  vec2 q=p/uPx;
  return a*uPx*((vec2(vn(q/34.+s*7.13),vn(q/34.+s*3.71+40.))-.5)*3.4+(vec2(vn(q/9.+s*5.3),vn(q/9.-s*2.9))-.5)*1.1);
}
vec4 A(vec2 p) {
  return vec4(texture(tA,p/uRes).rgb,1.);
}
vec4 B(vec2 p) {
  return vec4(.5,.5,0.,texture(tB,p/uRes).r);
}
const vec2 K[8]=vec2[8](vec2(1,0),vec2(.707,.707),vec2(0,1),vec2(-.707,.707),vec2(-1,0),vec2(-.707,-.707),vec2(0,-1),vec2(.707,-.707));
float dif(vec4 a,vec4 b) {
  return max(step(.0019,abs(a.a-b.a)),.85*smoothstep(.30,.62,length(a.xy-b.xy)*2.));
}
float hatch(vec2 p,float ang,float gap,float d,float s) {
  float c=cos(ang),n=sin(ang);
  vec2 q=vec2(c*p.x+n*p.y,-n*p.x+c*p.y)/uPx;
  q.x+=(vn(q/vec2(60.,24.)+s*3.1)-.5)*gap*1.5;
  float k=q.x/gap,w=h1(vec2(floor(k),s));
  float f=abs(fract(k)-.5)*2.;
  float t=d*(.62+.6*w)*(.7+.6*vn(vec2(floor(k)*7.3,q.y/26.+s)));
  return smoothstep(t+.24,t-.06,f);
}
// people are written as .25 or .75
void main() {
  vec2 p=gl_FragCoord.xy,a=p+wob(p,uSeed,1.);
  vec4 c=B(a),m=A(a);
  float hot=step(.5,c.b);
  bool who=c.b>.2&&c.b<.9;
  if(uDim>0.) for(int i=0;i<4;i++) hot=max(hot,step(.5,B(a+K[i*2]*2.6*uPx).b));
  float dim=1.-uDim*.66*(1.-hot),r=(1.32+uDim*hot*1.0)*uPx;
  float e=0.,ln=m.a,ink=m.b;
  vec4 mm=m;
  for(int i=0;i<8;i++) {
    vec2 q=a+K[i]*r;
    e+=dif(c,B(q));
    if((i&1)==0) {
      vec4 z=A(a+K[i]*r*.6);
      ln=max(ln,A(q).a);
      ink+=z.b;
    }
  }
  ink/=5.;
  float line=smoothstep(.10,.36,e/8.)*(.80+.35*vn(p/uPx/13.+uSeed));
  vec2 g=p+wob(p,uSeed+31.,2.0);
  vec4 c2=B(g);
  float e2=0.;
  for(int i=0;i<4;i++) e2+=dif(c2,B(g+K[i*2]*r*.62));
  float line2=smoothstep(.12,.5,e2/4.)*.5;
  // ink values .04 .08 .12 .16 are colour numbers, not ink
  vec3 PA=uPA,IN=uIN,RE=uRE;
  float bl=9.;
  if(uW<1.) bl=uW*1.25-distance(p,uAt)/length(uRes)-.16*(vn(p/uPx/46.)-.5)-.05*(vn(p/uPx/11.)-.5);
  bool old=bl<0.;
  if(old) {
    PA=uP0;
    IN=uI0;
    RE=uR0;
  }
  if(who&&PA.r<IN.r) {
    PA=IN;
    IN=vec3(.10,.13,.20);
  }
  if(uInv>.5) {
    vec3 k=PA;
    PA=IN;
    IN=k;
  }
  int hu=int(floor(m.b*25.+.5));
  if(hu>0&&hu<5) RE=old?uC0[hu-1]:uC[hu-1];
  vec2 h=p-uPan;
  float red=clamp(m.r,0.,1.),sh=clamp(m.g,0.,1.);
  vec3 col=PA;
  float fr=red<.7?red*.52:mix(.36,.93,(red-.7)/.3);
  col=mix(col,RE,fr*dim);
  col=mix(col,RE,step(.2,red)*hatch(h,.55,5.3,.30+red*.42,uSeed)*.86*dim);
  float gy=mix(.42,.72,ln)*dim;
  col=mix(col,IN,step(.12,sh)*hatch(h,-.62,6.7,.10+sh*.52,uSeed)*gy);
  col=mix(col,IN,smoothstep(.62,.7,sh)*hatch(h,.80,7.1,.10+sh*.40,uSeed+3.)*gy);
  float L=max(line,line2)*ln;
  col=mix(col,IN,clamp(L,0.,1.)*.94*dim);
  col=mix(col,IN,smoothstep(.25,.6,ink)*.95*dim);
  float sp=h1(floor(p/uPx*1.15)+floor(uSeed*13.));
  col=mix(col,PA,step(.80,sp)*.42*step(.02,distance(col,PA)));
  if(abs(bl)<.012) col=mix(uIN,uP0,.25);
  o=vec4(col,1.);
}`;
