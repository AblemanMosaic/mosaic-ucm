#include "persistence.h"
static void copy(void*d,const void*s,u64 n){u8*a=d;const u8*b=s;for(u64 i=0;i<n;i++)a[i]=b[i];}
static void zero(void*d,u64 n){u8*a=d;for(u64 i=0;i<n;i++)a[i]=0;}
static int eq(const void*a,const void*b,u64 n){const u8*x=a,*y=b;u8 v=0;for(u64 i=0;i<n;i++)v|=x[i]^y[i];return v==0;}
static int nz(const u8*a,u64 n){u8 v=0;for(u64 i=0;i<n;i++)v|=a[i];return v!=0;}
static u64 get(const u8*p){u64 x=0;for(u64 i=0;i<8;i++)x|=(u64)p[i]<<(8*i);return x;}
static void put(u8*p,u64 x){for(u64 i=0;i<8;i++)p[i]=(u8)(x>>(8*i));}
static const u8 magic[8]={'M','S','S','R','0','6','5',1};
static u8* row(u8*b,u64 i){return b+R065_HEADER+i*R065_ROW;}
static const u8* crow(const u8*b,u64 i){return b+R065_HEADER+i*R065_ROW;}
static void encode(u8*b,const R065Event*e){put(b,e->kind);put(b+8,e->source_seq);put(b+16,e->tick);put(b+24,e->reserved);copy(b+32,e->claim,32);copy(b+64,e->permit,32);copy(b+96,e->scope,32);copy(b+128,e->source,32);copy(b+160,e->evidence,32);copy(b+192,e->intent,32);copy(b+224,e->receipt,32);}
static void decode(R065Event*e,const u8*b){e->kind=get(b);e->source_seq=get(b+8);e->tick=get(b+16);e->reserved=get(b+24);copy(e->claim,b+32,32);copy(e->permit,b+64,32);copy(e->scope,b+96,32);copy(e->source,b+128,32);copy(e->evidence,b+160,32);copy(e->intent,b+192,32);copy(e->receipt,b+224,32);}
static u32 seed(const u8*b,u8*out){u8 a[56];copy(a,b,16);copy(a+16,b+24,40);return mss_r055_hash_single(a,56,out,32)?R065_IO:0;}
static u32 digest(const u8*b,u8*out){return mss_r055_hash_single(b,288,out,32)?R065_IO:0;}
static void header(u8*b,u32 role,const u8*w){zero(b,R065_HEADER);copy(b,magic,8);put(b+8,role);copy(b+24,w,32);}
static int header_ok(const u8*b,u64 len,u32 role,const u8*w){if(len<R065_HEADER||len>R065_CAP||!eq(b,magic,8)||get(b+8)!=role||!eq(b+24,w,32)||nz(b+56,8))return 0;u64 count=get(b+16);return count<=R065_MAX_EVENTS&&len==R065_HEADER+count*R065_ROW;}
static int form(const R065Event*e){if(e->reserved||!e->source_seq||e->source_seq>64||e->tick>0x7fffffffffffffffULL||!nz(e->source,32))return 0;
 if(e->kind==R065_CHECKPOINT)return !nz(e->claim,32)&&!nz(e->permit,32)&&!nz(e->scope,32)&&!nz(e->evidence,32)&&!nz(e->intent,32)&&!nz(e->receipt,32);
 if(!nz(e->claim,32)||!nz(e->permit,32)||!nz(e->scope,32)||!nz(e->evidence,32))return 0;
 if(e->kind==R065_CLAIM||e->kind==R065_REFUSED)return !nz(e->intent,32)&&!nz(e->receipt,32);
 if(e->kind==R065_INTENT)return nz(e->intent,32)&&!nz(e->receipt,32);
 return (e->kind==R065_RECEIPT||e->kind==R065_TERMINAL)&&nz(e->intent,32)&&nz(e->receipt,32);
}
static int same_identity(const R065Event*a,const R065Event*b){return eq(a->claim,b->claim,32)&&eq(a->permit,b->permit,32)&&eq(a->scope,b->scope,32);}
static int same_observation(const R065Event*a,const R065Event*b){return a->source_seq==b->source_seq&&a->tick==b->tick&&eq(a->source,b->source,32);}
static int same_intent(const R065Event*a,const R065Event*b){return same_identity(a,b)&&same_observation(a,b)&&eq(a->evidence,b->evidence,32)&&eq(a->intent,b->intent,32);}
static u64 find_last(const u8*b,u64 n,const u8*claim,R065Event*last){for(u64 i=n;i>0;i--){const u8*r=crow(b,i-1);if(get(r)!=R065_CHECKPOINT&&eq(r+32,claim,32)){decode(last,r);return last->kind;}}return 0;}
static int checkpoint(const u8*b,u64 n,R065Event*e){for(u64 i=n;i>0;i--){const u8*r=crow(b,i-1);if(get(r)==R065_CHECKPOINT){decode(e,r);return 1;}}return 0;}
static int used(const u8*b,u64 n,const R065Event*e){for(u64 i=0;i<n;i++){const u8*r=crow(b,i);if(get(r)==R065_CHECKPOINT)continue;if(eq(r+32,e->claim,32)||eq(r+64,e->permit,32)||eq(r+96,e->scope,32))return 1;}return 0;}
static int duplicate_intent(const u8*b,u64 n,const R065Event*e){for(u64 i=0;i<n;i++){const u8*r=crow(b,i);if((get(r)==R065_INTENT||get(r)==R065_RECEIPT)&&eq(r+192,e->intent,32))return 1;}return 0;}
static u32 local(const u8*b,u64 n,u32 role,const R065Event*e){if(!form(e))return R065_FORMAT;
 if(role==R065_CUSTODY){if(e->kind!=R065_RECEIPT)return R065_STATE;if(used(b,n,e)||duplicate_intent(b,n,e))return R065_CONSUMED;for(u64 i=0;i<n;i++)if(eq(crow(b,i)+224,e->receipt,32))return R065_CONSUMED;return 0;}
 R065Event prior;zero(&prior,sizeof(prior));int has=checkpoint(b,n,&prior);
 if(e->kind==R065_CHECKPOINT){if(!has)return 0;if(mss_r051_r065_monotone(e->source_seq,e->tick,prior.source_seq,prior.tick))return R065_STATE;if(e->source_seq==prior.source_seq&&!eq(e->source,prior.source,32))return R065_STATE;if(same_observation(e,&prior))return R065_CONSUMED;return 0;}
 if(e->kind!=R065_TERMINAL&&(!has||!same_observation(e,&prior)))return R065_STATE;
 R065Event last;zero(&last,sizeof(last));u64 state=find_last(b,n,e->claim,&last);
 if(e->kind==R065_CLAIM&&used(b,n,e))return R065_CONSUMED;
 if(!mss_r051_r065_transition(state,e->kind))return state?R065_CONSUMED:R065_STATE;
 if(state&&!same_identity(e,&last))return R065_STATE;
 if(e->kind==R065_INTENT&&duplicate_intent(b,n,e))return R065_CONSUMED;
 if(e->kind==R065_TERMINAL&&!same_intent(e,&last))return R065_STATE;
 return 0;}
static u32 scan(const u8*b,u64 len,u32 role,const u8*w,u8*head){if(!header_ok(b,len,role,w))return R065_FORMAT;u32 rc=seed(b,head);if(rc)return rc;u64 n=get(b+16);for(u64 i=0;i<n;i++){const u8*r=crow(b,i);u8 d[32];R065Event e;decode(&e,r);if(!eq(r+256,head,32))return R065_FORMAT;rc=digest(r,d);if(rc)return rc;if(!eq(r+288,d,32))return R065_FORMAT;rc=local(b,i,role,&e);if(rc)return R065_FORMAT;copy(head,d,32);}return 0;}
/* Each receipt must correspond to an existing committed intent (possibly terminal),
 * and every terminal must have the exact independent receipt. No live verifier claim. */
static u32 cross(const u8*c,const u8*p){u64 cn=get(c+16),pn=get(p+16);for(u64 i=0;i<pn;i++){R065Event e,last;decode(&e,crow(p,i));u64 state=find_last(c,cn,e.claim,&last);if((state!=R065_INTENT&&state!=R065_TERMINAL)||!same_intent(&e,&last)||(state==R065_TERMINAL&&!eq(e.receipt,last.receipt,32)))return R065_FORMAT;}
 for(u64 i=0;i<cn;i++){const u8*r=crow(c,i);if(get(r)==R065_TERMINAL){R065Event e,pay;decode(&e,r);if(find_last(p,pn,e.claim,&pay)!=R065_RECEIPT||!same_intent(&e,&pay)||!eq(e.receipt,pay.receipt,32))return R065_FORMAT;}}return 0;}
/* Reserve completion space for every existing claim: two events for CLAIMED,
 * one for UNKNOWN. Full stores refuse new work, never overwrite history. */
static u32 capacity(const u8*b,u64 n,const R065Event*e){u64 reserve=0;for(u64 i=0;i<n;i++){const u8*r=crow(b,i);if(get(r)!=R065_CLAIM)continue;R065Event last;u64 state=find_last(b,n,r+32,&last);if(state==R065_CLAIM)reserve+=2;else if(state==R065_INTENT)reserve++;}if(e->kind==R065_CLAIM)reserve+=2;if(e->kind==R065_INTENT||e->kind==R065_TERMINAL)reserve--;if(e->kind==R065_REFUSED)reserve-=2;return n+1+reserve>R065_MAX_EVENTS?R065_FULL:0;}
static u32 add(u8*b,const R065Event*e,const u8*head,u64*len){u64 n=get(b+16);if(n>=R065_MAX_EVENTS)return R065_FULL;u8*r=row(b,n);encode(r,e);copy(r+256,head,32);u32 rc=digest(r,r+288);if(rc)return rc;put(b+16,n+1);*len=R065_HEADER+(n+1)*R065_ROW;return 0;}
static u32 closed(u64 h,u32 rc){return mss_r065_close(h)?(rc==0?R065_UNKNOWN_IO:rc):rc;}
u32 mss_r065_init(const u8*w,R065Workspace*x){if(!w||!x||!nz(w,32))return R065_FORMAT;u64 l=0,a=0,b=0;u32 rc=mss_r065_open(R065_COORD,1,x->coord,R065_CAP,&l,&a);if(rc)return rc;rc=mss_r065_open(R065_CUSTODY,1,x->custody,R065_CAP,&l,&b);if(rc)return closed(a,rc);header(x->coord,R065_COORD,w);header(x->custody,R065_CUSTODY,w);rc=mss_r065_commit(a,x->coord,R065_HEADER);if(!rc){rc=mss_r065_commit(b,x->custody,R065_HEADER);if(rc)rc=R065_UNKNOWN_IO;}rc=closed(b,rc);return closed(a,rc);}
static u32 access(const u8*w,R065Workspace*x,const R065Event*e,R065Summary*s){if(!w||!x||!nz(w,32))return R065_FORMAT;u64 cl=0,pl=0,a=0,b=0;u8 ch[32],ph[32];u32 rc=mss_r065_open(R065_COORD,0,x->coord,R065_CAP,&cl,&a);if(rc)return rc;rc=mss_r065_open(R065_CUSTODY,0,x->custody,R065_CAP,&pl,&b);if(rc)return closed(a,rc);rc=scan(x->coord,cl,R065_COORD,w,ch);if(!rc)rc=scan(x->custody,pl,R065_CUSTODY,w,ph);if(!rc)rc=cross(x->coord,x->custody);
 if(!rc&&e){u64 cn=get(x->coord+16),pn=get(x->custody+16);R065Event last;u32 role=e->kind==R065_RECEIPT?R065_CUSTODY:R065_COORD;u8*buf=role==R065_CUSTODY?x->custody:x->coord;u64 n=role==R065_CUSTODY?pn:cn;rc=local(buf,n,role,e);
  if(!rc&&e->kind==R065_RECEIPT){if(find_last(x->coord,cn,e->claim,&last)!=R065_INTENT||!same_intent(e,&last))rc=R065_STATE;}
  if(!rc&&e->kind==R065_TERMINAL){if(find_last(x->custody,pn,e->claim,&last)!=R065_RECEIPT||!same_intent(e,&last)||!eq(e->receipt,last.receipt,32))rc=R065_STATE;}
  if(!rc&&role==R065_COORD)rc=capacity(buf,n,e);
  if(!rc){u64 len;rc=add(buf,e,role==R065_CUSTODY?ph:ch,&len);if(!rc)rc=mss_r065_commit(role==R065_CUSTODY?b:a,buf,len);}
 }
 if(!rc&&s){zero(s,sizeof(*s));s->coord_count=get(x->coord+16);s->custody_count=get(x->custody+16);copy(s->coord_head,ch,32);copy(s->custody_head,ph,32);R065Event e2,last;if(checkpoint(x->coord,s->coord_count,&e2)){s->source_seq=e2.source_seq;s->tick=e2.tick;copy(s->source,e2.source,32);}for(u64 i=0;i<s->coord_count;i++){const u8*r=crow(x->coord,i);if(get(r)!=R065_CLAIM)continue;switch(find_last(x->coord,s->coord_count,r+32,&last)){case R065_CLAIM:s->claimed++;break;case R065_INTENT:s->unknown++;break;case R065_REFUSED:s->refused++;break;case R065_TERMINAL:s->terminal++;break;default:rc=R065_FORMAT;}}}
 rc=closed(b,rc);return closed(a,rc);}
u32 mss_r065_append(const u8*w,const R065Event*e,R065Workspace*x){return e?access(w,x,e,0):R065_FORMAT;}
u32 mss_r065_inspect(const u8*w,R065Workspace*x,R065Summary*s){if(!s)return R065_FORMAT;zero(s,sizeof(*s));u32 rc=access(w,x,0,s);if(rc)zero(s,sizeof(*s));return rc;}
static int digit(u8 c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;return -1;}
u32 mss_r065_checkpoint_from_r064(const R064Observation*o,R065Event*e){if(!o||!e)return R065_FORMAT;zero(e,sizeof(*e));if(o->head[64]||o->source_sequence==0||o->source_sequence>64||o->current.now<o->observed_at||o->current.now>o->valid_until||o->current.now>0x7fffffffffffffffULL)return R065_FORMAT;for(u64 i=0;i<32;i++){int a=digit(o->head[2*i]),b=digit(o->head[2*i+1]);if(a<0||b<0){zero(e,sizeof(*e));return R065_FORMAT;}e->source[i]=(u8)(a*16+b);}if(!nz(e->source,32)){zero(e,sizeof(*e));return R065_FORMAT;}e->kind=R065_CHECKPOINT;e->source_seq=o->source_sequence;e->tick=o->current.now;return 0;}
