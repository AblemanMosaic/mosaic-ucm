#include "cgrk_packed.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#include <ctype.h>
/* Simple decimal token transport for bounded CEIR graph-operation fixture.
 * No native JSON or general CEIR parser claim. */
static int token(uint32_t limit,uint32_t *out){
    int ch; do{ch=getchar();}while(ch!=EOF&&isspace((unsigned char)ch));
    if(ch<'0'||ch>'9')return 0;
    uint32_t x=0u;
    do{uint32_t d=(uint32_t)(ch-'0');if(d>limit || x>(limit-d)/10u)return 0;x=x*10u+d;ch=getchar();}while(ch>='0'&&ch<='9');
    if(ch!=EOF&&!isspace((unsigned char)ch))return 0;
    *out=x;return 1;
}
static int load(cgpk_edge *e,uint32_t *m){
    if(!token(CGPK_MAX_EDGES,m))return 0;
    for(uint32_t i=0;i<*m;++i)if(!token(CGPK_MAX_VERTICES-1u,&e[i].src)||!token(CGPK_MAX_VERTICES-1u,&e[i].dst))return 0;
    return 1;
}
static int emit(const cgpk_context *c,const cgpk_report *r,uint64_t *rows){
    cgpk_info info; if(cgpk_get_info(c,&info)!=CGPK_OK||cgpk_read_rows(c,rows,CGPK_MAX_VERTICES*CGPK_WORDS)!=CGPK_OK)return 0;
    printf("{\"vertices\":%" PRIu32 ",\"rows\":[",info.vertices);
    for(uint32_t i=0;i<info.vertices;++i){int first=1;if(i)putchar(',');putchar('[');
        for(uint32_t j=0;j<info.vertices;++j){
            if((rows[(size_t)i*info.words_per_row+j/64u]&(UINT64_C(1)<<(j%64u)))!=0u){if(!first)putchar(',');printf("%" PRIu32,j);first=0;}
        }
        putchar(']');
    }
    printf("],\"affected\":[");if(r!=NULL){int first=1;for(uint32_t i=0;i<info.vertices;++i)if((r->affected[i/64u]&(UINT64_C(1)<<(i%64u)))!=0u){if(!first)putchar(',');printf("%" PRIu32,i);first=0;}}
    printf("],\"physical_rows\":%" PRIu32 ",\"authority_effect\":\"NONE\"}\n",r==NULL?info.vertices:r->physical_rows);return !ferror(stdout);
}
int main(int argc,char **argv){
    uint32_t strategy=CGPK_SELECTIVE,n,m,p;int code=2;cgpk_context *c=NULL;
    if(argc==2&&strcmp(argv[1],"--version")==0){printf("cgpk ABI %" PRIu32 "\n",cgpk_version());return 0;}
    if(argc==2&&strcmp(argv[1],"--full")==0)strategy=CGPK_FULL;else if(argc!=1)return 2;
    cgpk_edge *edges=malloc(CGPK_MAX_EDGES*sizeof(*edges));uint64_t *rows=malloc(CGPK_MAX_VERTICES*CGPK_WORDS*sizeof(*rows));
    if(edges==NULL||rows==NULL)goto done;
    if(!token(CGPK_MAX_VERTICES,&n)||!load(edges,&m)||!token(512u,&p))goto done;
    if(cgpk_create(n,edges,m,&c)!=CGPK_OK||!emit(c,NULL,rows))goto done;
    for(uint32_t i=0;i<p;++i){cgpk_report report;if(!load(edges,&m)||cgpk_patch(c,edges,m,strategy,&report)!=CGPK_OK||!emit(c,&report,rows))goto done;}
    {int ch;do{ch=getchar();}while(ch!=EOF&&isspace((unsigned char)ch));if(ch!=EOF||ferror(stdin))goto done;}
    code=fflush(stdout)==0?0:2;
 done:cgpk_destroy(c);free(edges);free(rows);return code;
}
