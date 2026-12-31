/* Public-only strict-subgroup Ed25519 verification candidate (RFC 8032).
 * No private key, scalar signing, secret constant-time claim or enrollment. */
#include "ed25519.h"
typedef struct {uint64_t a[16];} F;
typedef struct {F x,y,z,t;} P;
static const F prime={{65517,65535,65535,65535,65535,65535,65535,65535,65535,65535,65535,65535,65535,65535,65535,32767}};
static const F one={{1}},zero={{0}};
static const F d={{30883,4953,19914,30187,55467,16705,2637,112,59544,30585,16505,36039,65139,11119,27886,20995}};
static const F sqrtm1={{41136,18958,6951,50414,58488,44335,6150,12099,55207,15867,153,11085,57099,20417,9344,11139}};
static const uint8_t L[32]={237,211,245,92,26,99,18,88,214,156,247,162,222,249,222,20,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,16};
static const uint8_t inv_exp[32]={235,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,127};
static const uint8_t sqrt_exp[32]={254,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,15};
static int fcmp(F a,F b){for(int i=15;i>=0;i--){if(a.a[i]>b.a[i])return 1;if(a.a[i]<b.a[i])return -1;}return 0;}
/* Fold high bit using 2^255 = 19 mod p. All intermediate bounds < 2^48.
 * 3 carry passes suffice for bounded product/add/sub inputs; no secret data. */
static F norm(F a){for(unsigned pass=0;pass<3;pass++){for(unsigned i=0;i<15;i++){a.a[i+1]+=a.a[i]>>16;a.a[i]&=65535;}a.a[0]+=19*(a.a[15]>>15);a.a[15]&=32767;}if(fcmp(a,prime)>=0){uint64_t borrow=0;for(unsigned i=0;i<16;i++){uint64_t v=prime.a[i]+borrow;borrow=a.a[i]<v;a.a[i]=(a.a[i]-v)&65535;}}return a;}
static F fa(F a,F b){for(unsigned i=0;i<16;i++)a.a[i]+=b.a[i];return norm(a);}
static F fs(F a,F b){/* a+2p-b nonnegative in each limb */for(unsigned i=0;i<16;i++)a.a[i]+=2*prime.a[i]-b.a[i];return norm(a);}
static F fm(F a,F b){uint64_t w[31]={0};for(unsigned i=0;i<16;i++)for(unsigned j=0;j<16;j++)w[i+j]+=a.a[i]*b.a[j];for(unsigned i=16;i<31;i++)w[i-16]+=38*w[i];F x;for(unsigned i=0;i<16;i++)x.a[i]=w[i];return norm(x);}
static F fp(F a,const uint8_t e[32]){F x=one;for(int i=254;i>=0;i--){x=fm(x,x);if((e[i/8]>>(i%8))&1)x=fm(x,a);}return x;}
static int fe(F a,F b){return fcmp(a,b)==0;}
static P identity(void){return (P){zero,one,one,zero};}
/* Complete extended Edwards addition, a=-1. */
static P pa(P p,P q){F a=fm(fs(p.y,p.x),fs(q.y,q.x)),b=fm(fa(p.y,p.x),fa(q.y,q.x)),c=fm(fm(p.t,q.t),fa(d,d)),dd=fm(p.z,fa(q.z,q.z)),e=fs(b,a),f=fs(dd,c),g=fa(dd,c),h=fa(b,a);return(P){fm(e,f),fm(g,h),fm(f,g),fm(e,h)};}
static P pm(P p,const uint8_t *scalar,unsigned len){P q=identity();for(int i=(int)len*8-1;i>=0;i--){q=pa(q,q);if((scalar[i/8]>>(i%8))&1)q=pa(q,p);}return q;}
static int pe(P a,P b){return fe(fm(a.x,b.z),fm(b.x,a.z))&&fe(fm(a.y,b.z),fm(b.y,a.z));}
static int decode(P *out,const uint8_t b[32]){F y;for(unsigned i=0;i<16;i++)y.a[i]=b[2*i]|((uint64_t)b[2*i+1]<<8);unsigned sign=(unsigned)(y.a[15]>>15);y.a[15]&=32767;if(fcmp(y,prime)>=0)return 0;F y2=fm(y,y),v=fa(fm(d,y2),one),u=fs(y2,one);if(fe(v,zero))return 0;F x2=fm(u,fp(v,inv_exp)),x=fp(x2,sqrt_exp);if(!fe(fm(x,x),x2))x=fm(x,sqrtm1);if(!fe(fm(x,x),x2)||(fe(x,zero)&&sign))return 0;if((x.a[0]&1)!=sign)x=fs(zero,x);*out=(P){x,y,one,fm(x,y)};return 1;}
static int scalar_lt(const uint8_t*s,const uint8_t*t){for(int i=31;i>=0;i--){if(s[i]<t[i])return 1;if(s[i]>t[i])return 0;}return 0;}
/* Scatter challenge uses the exact retained SHA-512 arithmetic leaves. */
#include "sha2_parts.h"
MccStatus mss_r0604_ed25519(MccBytes pk,MccBytes msg,MccBytes sig){
 if(!pk.ptr||!sig.ptr||(!msg.ptr&&msg.bytes)||pk.bytes!=32||sig.bytes!=64)return MCC_INVALID;if(msg.bytes>MCC_MAX_FRAME-128)return MCC_RESOURCE_HELD;
 if(!scalar_lt(sig.ptr+32,L))return MCC_INVALID;
 P a,r,b;uint8_t base[32];base[0]=0x58;for(unsigned i=1;i<32;i++)base[i]=0x66;
 if(!decode(&a,pk.ptr)||!decode(&r,sig.ptr)||!decode(&b,base))return MCC_INVALID;
 /* Strict subgroup profile: both public points nonidentity in the order-L subgroup. */
 P id=identity();if(pe(a,id)||pe(r,id)||!pe(pm(a,L,32),id)||!pe(pm(r,L,32),id))return MCC_INVALID;
 uint8_t h[64];mss_r0604_sha2_parts(1,(MccBytes[]){{sig.ptr,32},{pk.ptr,32},msg},3,h);return pe(pm(b,sig.ptr+32,32),pa(r,pm(a,h,64)))?MCC_OK:MCC_INVALID;
}
