// One evening, kept as separate layers of light. Turning on a lamp adds that lamp's own light.
export const quadV = `#version 300 es
precision highp float; layout(location=0) in vec2 q; out vec2 uv; void main(){ uv=q*.5+.5; gl_Position=vec4(q,0.,1.); }`;

const common = `#version 300 es
precision highp float; in vec2 uv; out vec4 o;
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float noise(float x){ float i=floor(x), f=fract(x); f=f*f*(3.-2.*f); return mix(hash(vec2(i,7.)),hash(vec2(i+1.,7.)),f); }
vec4 pack(vec3 c){ return vec4(sqrt(clamp(c/8.,0.,1.))+(hash(gl_FragCoord.xy)-.5)/255.,1.); }
vec3 unpack(vec4 c){ return c.rgb*c.rgb*8.; }`;

export const mixF = `${common}
uniform sampler2D A0,A1,A2,A3,A4,AD,B0,B1,B2,B3,B4,BD;
uniform float ma[5], mb[5], w[5], r[5]; uniform vec4 fit; uniform vec2 par; uniform float cross_, time, ev, beat, two; uniform vec3 stageA, stageB, sky; uniform float asp;
vec2 plate(vec2 p){ return p*fit.xy+fit.zw; }
float near(sampler2D D, vec2 u, out vec2 v){ float z=texture(D,u).r; v=u-par*(z-.1); z=texture(D,v).r; v=u-par*(z-.1); return z; }
vec3 lit(sampler2D L, vec2 u, float m){ vec3 c=texture(L,u).rgb; return c*c*m; }
void lamps(float d, vec2 u, out vec4 m, out vec3 st){
  float far=clamp(d/46.,0.,1.);
  m.x=smoothstep(0.,.14,r[1]*1.16-far);                                   // wires, one after another
  m.y=smoothstep(0.,.10,r[2]*1.12-clamp(d/26.,0.,1.));                    // the path, step by step
  m.z=smoothstep(0.,1.,r[3]);
  m.w=smoothstep(0.,.18,r[4]*1.2-abs(u.x-.5)*1.7);                        // the house, from the door outwards
  float side=u.x<.5?0.:40.; float f=.86+.2*noise(time*7.+side+floor(d*1.3)*9.)+.07*noise(time*19.+floor(d*2.)*3.);
  m.y*=f; m.x*=1.+.06*sin(time*1.7+floor(d*.7)*2.3);
  float x=smoothstep(.3,.7,u.x+.12*sin(time*.6)); st=mix(vec3(1.),mix(stageA,stageB,x),beat>=0.?1.:0.); if(beat>0.) st*=.72+.5*beat;
}
vec3 sceneA(vec2 u, out float d){ vec2 v; float z=near(AD,u,v); d=1.5/max(z,.004); vec4 m; vec3 st; lamps(d,v,m,st);
  return lit(A0,v,ma[0])*w[0]*sky+lit(A1,v,ma[1])*w[1]*m.x+lit(A2,v,ma[2])*w[2]*m.y+lit(A3,v,ma[3])*w[3]*m.z*st+lit(A4,v,ma[4])*w[4]*m.w; }
vec3 sceneB(vec2 u, out float d){ vec2 v; float z=near(BD,u,v); d=1.5/max(z,.004); vec4 m; vec3 st; lamps(d,v,m,st);
  return lit(B0,v,mb[0])*w[0]*sky+lit(B1,v,mb[1])*w[1]*m.x+lit(B2,v,mb[2])*w[2]*m.y+lit(B3,v,mb[3])*w[3]*m.z*st+lit(B4,v,mb[4])*w[4]*m.w; }
void main(){
  vec2 u=plate(uv); float d; vec3 c=sceneA(u,d);
  if(two>.5){ float e; vec3 b=sceneB(u,e); float q=min(d,e); float k=smoothstep(0.,.22,cross_*1.3-clamp(q/34.,0.,1.)-.08*hash(floor(u*vec2(90.,50.)))); c=mix(c,b,k); d=mix(d,e,step(.5,k)); }
  o=pack(c*ev);
}`;

/** Keeps only what shines, small. */
export const glowF = `${common}
uniform sampler2D pic; uniform vec2 px; void main(){ vec3 s=vec3(0.); for(int i=0;i<4;i++) for(int j=0;j<4;j++) s+=unpack(texture(pic,uv+(vec2(float(i),float(j))-1.5)*px)); s/=16.; float p=max(s.r,max(s.g,s.b)); s*=clamp((p-.55)/max(p,.001),0.,1.); o=pack(min(s,vec3(6.))); }`;
export const blurF = `${common}
uniform sampler2D pic; uniform vec2 dir; void main(){ vec3 s=unpack(texture(pic,uv))*.196; float g[4]=float[4](.175,.121,.065,.041); for(int i=0;i<4;i++){ vec2 d=dir*(float(i)*2.+1.4); s+=(unpack(texture(pic,uv+d))+unpack(texture(pic,uv-d)))*g[i]; } o=pack(s); }`;

export const lastF = `${common}
uniform sampler2D pic, near_, wide, AD, P0, P1; uniform vec4 fit, fitP; uniform float time, asp, rain, inside, stars, passing, pmix, dim, tan_, shine; uniform vec2 par;
vec3 tone(vec3 c){ float p=max(c.r,max(c.g,c.b)); if(p>.72){ float t=1.-.0784/(p+.28-.72); c*=t/p; float g=1.-1./(.12*(p-t)+1.); c=mix(c,vec3(t),g); } return c; }
float drops(vec2 p, float k){ p.x+=p.y*.07; p*=vec2(34.*k,2.1*k); float col=floor(p.x); p.y+=time*(5.2+1.5*hash(vec2(col,k)))+hash(vec2(col,k*3.))*9.; vec2 f=fract(p); float on=step(.62,hash(vec2(col,floor(p.y)+k))); return on*smoothstep(.5,.0,abs(f.x-.5)*3.2)*smoothstep(0.,.25,f.y)*smoothstep(.75,.3,f.y); }
void main(){
  vec3 c=unpack(texture(pic,uv)), n=unpack(texture(near_,uv)), s=unpack(texture(wide,uv)); c+=(n*.42+s*.5)*shine;
  vec2 u=uv*fit.xy+fit.zw; float d=1.5/max(texture(AD,u).r,.004);
  if(stars>0.&&d>200.){ vec2 g=vec2(uv.x*asp,uv.y)*150.; vec2 i=floor(g); float h=hash(i); if(h>.985){ vec2 f=fract(g)-.5-(vec2(hash(i+3.),hash(i+9.))-.5)*.6; c+=vec3(.8,.86,1.)*stars*smoothstep(.16,.0,length(f))*(.35+.65*hash(i+1.))*(.75+.25*sin(time*2.+h*900.)); } }
  if(passing>0.){ vec2 v=uv*fitP.xy+fitP.zw; vec3 a=pow(texture(P0,v).rgb,vec3(2.2)), b=pow(texture(P1,v).rgb,vec3(2.2)); c=mix(c,mix(a,b,pmix),passing); }
  if(rain>0.){ float x=(u.x-.5)*2.*tan_*d, out_=inside>.5?smoothstep(9.0,9.9,abs(x))*step(d,120.)+step(120.,d):1.; vec2 q=vec2(uv.x*asp,uv.y); float a=drops(q,1.)*.55+drops(q+3.7,1.8)*.4+drops(q+1.3,3.1)*.28; vec3 l=vec3(.05,.06,.085)+s*.9+n*.35; c=mix(c,c*vec3(.8,.85,.95),rain*.5*out_)+a*l*rain*out_*1.15; }
  vec2 v=uv-.5; c*=1.-.42*dot(v,v); c*=dim; o=vec4(pow(clamp(tone(c),0.,1.),vec3(.4545))+(hash(gl_FragCoord.xy+fract(time))-.5)/170.,1.);
}`;
