/* Bounded execution of already byte-decoded instructions. Qualification only.
 * No native execution of guest bytes, OS loading, or effects beyond modeled streams.
 * The Python decoder remains a common dependency. All arithmetic is unsigned.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>

typedef struct { int64_t op,a,b,c,d; } Ins;
typedef struct { uint64_t steps, reads, writes, depth, stack, exit_code, size; unsigned char trace[32]; } Result;
enum { RET,CALL,JMP,AUIPC,JALR,CMP,COND,BRANCH,IMM,SHLI,MOVZ,MOVK,LOAD,STORE,BLOAD,BSTORE,SYSCALL,ADD,SUB,MUL,AND,OR,XOR,SLL,SRL };
static uint64_t get(const uint64_t *r,int arm,uint64_t sp,int i,int spok) { return arm&&i==31 ? (spok?sp:0) : !arm&&i==0 ? 0 : r[i]; }
static int put(uint64_t *r,int arm,uint64_t *sp,uint64_t *low,uint64_t base,uint64_t top,int i,uint64_t v,int spok) {
    if (arm&&i==31) { if(!spok)return 1; *sp=v; }
    else if (!arm&&i==0) return 1;
    else {r[i]=v; if(!arm&&i==2)*sp=v; else return 1;}
    if(*sp<base||*sp>top||*sp%16)return 0;
    if(*sp<*low)*low=*sp;
    return 1;
}
static int region(uint64_t addr,uint64_t n,uint64_t base,uint64_t top){return addr>=base&&addr<=top&&n<=top-addr;}
static uint64_t min(uint64_t a,uint64_t b){return a<b?a:b;}
static int flush(EVP_MD_CTX *h,uint32_t *trace,size_t *used){if(*used&&!EVP_DigestUpdate(h,trace,*used*4))return 0; *used=0;return 1;}
/* Return 0 on exit, 1 on step hold, negative on model/infrastructure failure.
 * Link-stack, memory, stream, alignment and trace obligations mirror the
 * original model; the interpreter is deliberately not a guest security sandbox. */
int mcct_model(const Ins *ins,uint64_t count,int arm,uint64_t entry,uint64_t base,uint64_t bytes,
 const unsigned char *raw,uint64_t rawlen,unsigned char *out,uint64_t outcap,uint64_t limit,uint64_t chunk,Result *res){
    if(!count||!bytes||bytes>=67108864||!limit||!chunk||base>UINT64_MAX-bytes)return -1;
    unsigned char *mem=calloc(1,(size_t)bytes); /* zero initialized RW segment */
    uint64_t *links=malloc((size_t)(bytes/8+1)*sizeof(uint64_t));
    EVP_MD_CTX *h=EVP_MD_CTX_new();
    uint32_t trace[16384];size_t used=0;unsigned int diglen=0;
    int rc=-2;if(!mem||!links||!h||!EVP_DigestInit_ex(h,EVP_sha256(),NULL))goto done;
    uint64_t r[32]={0},sp=0,top=base+bytes,low=top,pc=0,cursor=0,depth=0;
    int arg=arm?0:10,lr=arm?30:1,sysreg=arm?8:17,flags=0,eq=0,lo=0;
    memset(res,0,sizeof *res);res->exit_code=UINT64_MAX;
    #define RD(i,s) get(r,arm,sp,(int)(i),(s))
    #define WR(i,v,s) do{if(!put(r,arm,&sp,&low,base,top,(int)(i),(v),(s))){rc=-3;goto done;}}while(0)
    #define NEED(c,k) do{if(!(c)){rc=(k);goto done;}}while(0)
    #define PUSH(n) do{NEED(depth<bytes/8,-4);links[depth++]=(n);}while(0)
    for(uint64_t step=1;step<=limit;step++){
        NEED(pc%4==0&&pc/4<count&&pc<=UINT32_MAX,-5);
        const Ins *p=ins+pc/4;int64_t a=p->a,b=p->b,c=p->c,d=p->d;uint64_t next=pc+4,x,y,v,addr,n,off;
        trace[used++]=(uint32_t)pc;if(used==16384)NEED(flush(h,trace,&used),-2);
        switch(p->op){
        case RET: next=RD(lr,0)-entry;NEED(depth&&links[depth-1]==next,-6);depth--;break;
        case CALL: WR(lr,entry+next,0);PUSH(next);next=pc+a;break;
        case JMP: next=pc+a;break;
        case AUIPC: WR(a,entry+pc+b,0);break;
        case JALR: v=((RD(b,0)+c)&~UINT64_C(1))-entry;if(a==lr){PUSH(next);WR(a,entry+next,0);}else NEED(a==0,-7);next=v;break;
        case CMP: x=RD(a,0);y=RD(b,0);eq=x==y;lo=x<y;flags=1;break;
        case COND: NEED(flags&&a>=0&&a<=3,-8);if((a==0&&eq)||(a==1&&!eq)||(a==2&&!lo)||(a==3&&lo))next=pc+b;break;
        case BRANCH: x=RD(b,0);y=RD(c,0);NEED(a==0||a==1||a==6||a==7,-8);if((a==0&&x==y)||(a==1&&x!=y)||(a==6&&x<y)||(a==7&&x>=y))next=pc+d;break;
        case IMM: WR(a,RD(b,1)+c,1);break;
        case SHLI: NEED(c>=0&&c<64,-8);WR(a,RD(b,0)<<c,0);break;
        case MOVZ: case MOVK: NEED(c>=0&&c<64,-8);v=(uint64_t)b<<c; if(p->op==MOVK)v|=RD(a,0)&~(UINT64_C(65535)<<c);WR(a,v,0);break;
        case LOAD:case STORE:case BLOAD:case BSTORE:
            addr=RD(b,1)+c;n=(p->op==BLOAD||p->op==BSTORE)?1:8;NEED(addr%n==0&&region(addr,n,base,top),-9);off=addr-base;
            if(p->op==LOAD||p->op==BLOAD){v=0;memcpy(&v,mem+off,(size_t)n);WR(a,v,0);}else{v=RD(a,0);memcpy(mem+off,&v,(size_t)n);}break;
        case SYSCALL:
            x=RD(sysreg,0);y=RD(arg,0);addr=RD(arg+1,0);n=RD(arg+2,0);
            if(x==63){NEED(y==0&&region(addr,n,base,top),-10);v=min(min(n,rawlen-cursor),chunk);if(v)memcpy(mem+addr-base,raw+cursor,(size_t)v);cursor+=v;WR(arg,v,0);res->reads++;}
            else if(x==64){NEED(y==1&&region(addr,n,base,top),-10);v=min(n,chunk);NEED(v<=outcap-res->size,-11);if(v)memcpy(out+res->size,mem+addr-base,(size_t)v);res->size+=v;WR(arg,v,0);res->writes++;}
            else if(x==93){NEED(y!=0||(!depth&&sp==top),-6);NEED(y==0||!res->size,-12);res->exit_code=y;res->steps=step;rc=0;goto finish;}
            else{rc=-10;goto done;}break;
        default:
            x=RD(b,0);y=RD(c,0);
            switch(p->op){case ADD:v=x+y;break;case SUB:v=x-y;break;case MUL:v=x*y;break;case AND:v=x&y;break;case OR:v=x|y;break;case XOR:v=x^y;break;case SLL:v=x<<(y&63);break;case SRL:v=x>>(y&63);break;default:rc=-13;goto done;}
            WR(a,v,0);break;
        }
        if(depth>res->depth)res->depth=depth;
        pc=next;
    }
    res->steps=limit;rc=1;
finish:
    res->stack=top-low;
    if(!flush(h,trace,&used)||!EVP_DigestFinal_ex(h,res->trace,&diglen)||diglen!=32)rc=-2;
done:
    EVP_MD_CTX_free(h);free(mem);free(links);return rc;
}
