/* Fresh target-only test receiver, not part of the emitted kernel. Linux LP64. */
typedef unsigned long long u64;
typedef unsigned int u32;
_Static_assert(sizeof(u64)==8 && sizeof(u32)==4 && sizeof(void*)==8,"ABI");
extern u32 mcct_eval(const u64*,u64,u64*);
static long sys3(long n,long a,long b,long c) {
#if defined(__aarch64__)
    register long x0 __asm__("x0")=a, x1 __asm__("x1")=b, x2 __asm__("x2")=c, x8 __asm__("x8")=n;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x8) : "memory","cc");return x0;
#elif defined(__riscv) && __riscv_xlen == 64
    register long a0 __asm__("a0")=a, a1 __asm__("a1")=b, a2 __asm__("a2")=c, a7 __asm__("a7")=n;
    __asm__ volatile("ecall" : "+r"(a0) : "r"(a1),"r"(a2),"r"(a7) : "memory");return a0;
#else
#error Unsupported receiver target
#endif
}
static int transfer(long n,long fd,void* b,u64 size){
    unsigned char* p=b;u64 done=0;
    while(done<size){long r=sys3(n,fd,(long)(p+done),(long)(size-done));if(r==-4)continue;if(r<=0 || (u64)r>size-done)return 0;done+=(u64)r;}
    return 1;
}
int run(void){
    u64 req[6], in[6], out[3], response[3];unsigned char extra;
    if(!transfer(63,0,req,sizeof(req)))return 2;
    long r;do{r=sys3(63,0,(long)&extra,1);}while(r==-4);if(r!=0 || req[1]>3)return 2;
    in[0]=0x0123456789abcdefULL;in[5]=0x1122334455667788ULL;
    for(int i=0;i<4;i++)in[i+1]=req[i+2];
    out[0]=0xfedcba9876543210ULL;out[1]=0xdeadbeefcafebabeULL;out[2]=0x8877665544332211ULL;
    response[0]=mcct_eval(req[1]&1?0:in+1,req[0],req[1]&2?0:out+1);
    response[1]=out[1];response[2]=in[0]==0x0123456789abcdefULL && in[5]==0x1122334455667788ULL && out[0]==0xfedcba9876543210ULL && out[2]==0x8877665544332211ULL;
    for(int i=0;i<4;i++)if(in[i+1]!=req[i+2])response[2]=0;
    return transfer(64,1,response,sizeof(response))?0:3;
}
