/* Linux x86-64 witness only. Load extracted .text into anonymous RX memory.
   No PE loader, no Windows syscall or unwind execution is claimed. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <inttypes.h>
#include <errno.h>
#include <unistd.h>
typedef uint32_t (__attribute__((ms_abi)) *entry)(const uint64_t *, uint64_t, uint64_t *);
extern uint32_t call_checked(void *, const uint64_t *, uint64_t, uint64_t *, uint64_t *);
int main(int argc,char **argv) {
    if(argc!=9)return 10;
    FILE *f=fopen(argv[1],"rb");if(!f)return 11;
    unsigned char code[65536];size_t n=fread(code,1,sizeof code,f);if(ferror(f)||!feof(f)||!n){fclose(f);return 12;}fclose(f);
    void *p=mmap(NULL,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)return 13;
    memcpy(p,code,n);if(mprotect(p,n,PROT_READ|PROT_EXEC))return 14;
    uint64_t a[6]={UINT64_C(0x2468ace02468ace0),0,0,0,0,UINT64_C(0x13579bdf13579bdf)};
    uint64_t out[3]={UINT64_C(0x9876543212345678),UINT64_C(0xdeadbeefcafebabe),UINT64_C(0x123456789abcdef0)};
    uint64_t original[6];for(int i=0;i<4;i++)a[i+1]=strtoull(argv[5+i],NULL,10);memcpy(original,a,sizeof a);
    uint64_t count=strtoull(argv[2],NULL,10),mask=0;unsigned nulls=(unsigned)strtoul(argv[3],NULL,10),checked=(unsigned)strtoul(argv[4],NULL,10);
    uint64_t *ap=(nulls&1)?NULL:&a[1],*op=(nulls&2)?NULL:&out[1];
    uint32_t status=checked?call_checked(p,ap,count,op,&mask):((entry)p)(ap,count,op);
    printf("%" PRIu32 " %" PRIu64 " %" PRIu64 " %d\n",status,out[1],mask,(memcmp(a,original,sizeof a)==0&&out[0]==UINT64_C(0x9876543212345678)&&out[2]==UINT64_C(0x123456789abcdef0)));
    munmap(p,n);return 0;
}
