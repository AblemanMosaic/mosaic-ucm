#include "cgrk_packed.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);return 1;}}while(0)
int main(void){
    cgpk_context *a=NULL,*b=NULL;cgpk_info info;cgpk_report r,s;
    const cgpk_edge before[]={{0u,1u},{1u,2u},{1u,2u}};
    const cgpk_edge after[]={{0u,1u},{1u,3u},{3u,2u}};
    uint64_t rows[4],other[4];
    CHECK(cgpk_version()==1u);
    CHECK(cgpk_create(4u,before,3u,&a)==0);CHECK(cgpk_create(4u,before,3u,&b)==0);
    CHECK(cgpk_get_info(a,&info)==0&&info.vertices==4u&&info.words_per_row==1u);
    CHECK(cgpk_read_rows(a,rows,4u)==0);CHECK(rows[0]==7u&&rows[1]==6u&&rows[2]==4u&&rows[3]==8u);
    CHECK(cgpk_patch(a,after,3u,CGPK_SELECTIVE,&r)==0);CHECK(cgpk_patch(b,after,3u,CGPK_FULL,&s)==0);
    CHECK(r.affected[0]==11u&&r.affected_count==3u&&r.physical_rows==3u&&s.physical_rows==4u);
    CHECK(cgpk_read_rows(a,rows,4u)==0&&cgpk_read_rows(b,other,4u)==0&&memcmp(rows,other,sizeof rows)==0);
    CHECK(rows[0]==15u&&rows[1]==14u&&rows[2]==4u&&rows[3]==12u);
    CHECK(cgpk_patch(a,after,3u,CGPK_SELECTIVE,&r)==0&&r.physical_rows==0u);
    cgpk_destroy(a);cgpk_destroy(b);a=NULL;
    CHECK(cgpk_create(0u,NULL,0u,&a)==0);CHECK(cgpk_read_rows(a,NULL,0u)==0);CHECK(cgpk_patch(a,NULL,0u,CGPK_SELECTIVE,&r)==0&&r.affected_count==0u);cgpk_destroy(a);
    puts("PASS native contract: ABI, duplicates, closure, patch, empty graph, ownership");return 0;
}
