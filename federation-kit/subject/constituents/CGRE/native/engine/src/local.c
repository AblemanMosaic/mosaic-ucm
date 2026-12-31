#include "local.h"
#include <openssl/sha.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#define MAX_BYTES (64u*1024u*1024u)
_Noreturn void fail(const char *code){fprintf(stderr,"CG3_HELD:%s\n",code);exit(2);}
void need(int ok,const char *code){if(!ok)fail(code);}
J *obj(void){J *v=json_object_new_object();need(v!=NULL,"ALLOC");return v;}
J *ary(void){J *v=json_object_new_array();need(v!=NULL,"ALLOC");return v;}
J *str(const char *s0){J *v=json_object_new_string(s0);need(v!=NULL,"ALLOC");return v;}
J *num(int64_t n){J *v=json_object_new_int64(n);need(v!=NULL,"ALLOC");return v;}
void set(J *j,const char *key,J *v){need(json_object_object_add(j,key,v)==0,"ALLOC");}
void add(J *j,J *v){need(json_object_array_add(j,v)==0,"ALLOC");}
J *ref(J *v){return json_object_get(v);}
J *opt(J *j,const char *key){J *v=NULL;need(json_object_is_type(j,json_type_object),"OBJECT");(void)json_object_object_get_ex(j,key,&v);return v;}
J *get(J *j,const char *key){J *v=NULL;need(json_object_is_type(j,json_type_object)&&json_object_object_get_ex(j,key,&v),"KEY");return v;}
J *at(J *j,size_t i){need(json_object_is_type(j,json_type_array)&&i<json_object_array_length(j),"ARRAY_INDEX");return json_object_array_get_idx(j,i);}
size_t len(J *j){if(json_object_is_type(j,json_type_array))return json_object_array_length(j);need(json_object_is_type(j,json_type_object),"LENGTH");return (size_t)json_object_object_length(j);}
const char *s(J *j){need(json_object_is_type(j,json_type_string),"STRING");const char *v=json_object_get_string(j);need(strlen(v)==(size_t)json_object_get_string_len(j),"EMBEDDED_NUL");return v;}
int64_t integer(J *j){need(json_object_is_type(j,json_type_int),"INTEGER");return json_object_get_int64(j);}
uint32_t u(J *j,uint32_t max){int64_t n=integer(j);need(n>=0&&(uint64_t)n<=max,"INTEGER_LIMIT");return (uint32_t)n;}
int eq(J *a,J *b){return json_object_equal(a,b);}
int same(const char *a,const char *b){return strcmp(a,b)==0;}
static int cmpkey(const void *a,const void *b){return strcmp(*(char *const *)a,*(char *const *)b);}
char **keys(J *j,size_t *n){need(json_object_is_type(j,json_type_object),"OBJECT");*n=len(j);need(*n<=MAX_BYTES/sizeof(char *),"KEY_LIMIT");char **k=calloc(*n?*n:1,sizeof *k);need(k!=NULL,"ALLOC");size_t i=0;json_object_object_foreach(j,key,val){(void)val;k[i++]=key;}qsort(k,*n,sizeof *k,cmpkey);return k;}
void free_keys(char **k){free(k);}
J *copy(J *j){J *v=NULL;need(json_object_deep_copy(j,&v,NULL)==0,"COPY");return v;}
typedef struct {char *p;size_t n,cap;} Buf;
static void writeb(Buf *b,const char *p,size_t n){need(n<=MAX_BYTES&&b->n<=MAX_BYTES-n,"SERIAL_LIMIT");size_t want=b->n+n+1;if(want>b->cap){size_t cap=b->cap?b->cap:256;while(cap<want)cap*=2;char *q=realloc(b->p,cap);need(q!=NULL,"ALLOC");b->p=q;b->cap=cap;}memcpy(b->p+b->n,p,n);b->n+=n;b->p[b->n]='\0';}
static void w(Buf *b,const char *v){writeb(b,v,strlen(v));}
static void quote(Buf *b,const char *v){w(b,"\"");for(const unsigned char *p=(const unsigned char *)v;*p;p++){unsigned char c=*p;need(c<127,"NON_ASCII_PROFILE");switch(c){case '"':w(b,"\\\"");break;case '\\':w(b,"\\\\");break;case '\b':w(b,"\\b");break;case '\f':w(b,"\\f");break;case '\n':w(b,"\\n");break;case '\r':w(b,"\\r");break;case '\t':w(b,"\\t");break;default:if(c<32){char x[7];(void)snprintf(x,sizeof x,"\\u%04x",(unsigned)c);w(b,x);}else{char x=(char)c;writeb(b,&x,1);}break;}}w(b,"\"");}
static void ser(Buf *b,J *v,unsigned depth){need(depth<=128,"DEPTH");switch(json_object_get_type(v)){case json_type_null:w(b,"null");break;case json_type_boolean:w(b,json_object_get_boolean(v)?"true":"false");break;case json_type_int:w(b,json_object_to_json_string_ext(v,JSON_C_TO_STRING_PLAIN));break;case json_type_string:quote(b,s(v));break;case json_type_array:w(b,"[");for(size_t i=0;i<len(v);i++){if(i)w(b,",");ser(b,at(v,i),depth+1);}w(b,"]");break;case json_type_object:{size_t n;char **k=keys(v,&n);w(b,"{");for(size_t i=0;i<n;i++){if(i)w(b,",");quote(b,k[i]);w(b,":");ser(b,get(v,k[i]),depth+1);}w(b,"}");free_keys(k);break;}default:fail("NON_INTEGER_JSON");}}
char *canon(J *j){Buf b={0};ser(&b,j,0);return b.p;}
void digest(J *j,char out[65]){char *p=canon(j);unsigned char h[SHA256_DIGEST_LENGTH];need(SHA256((const unsigned char *)p,strlen(p),h)!=NULL,"SHA256");free(p);static const char hex[]="0123456789abcdef";for(size_t i=0;i<32;i++){out[2*i]=hex[h[i]>>4];out[2*i+1]=hex[h[i]&15];}out[64]='\0';}
void digest_without(J *j,const char *k,char out[65]){J *v=copy(j);json_object_object_del(v,k);digest(v,out);json_object_put(v);}
void verify_root(J *j,const char *key,const char *pin){char h[65];digest_without(j,key,h);need(same(h,pin)&&same(s(get(j,key)),pin),"ROOT_PIN");}
J *read_input(void){Buf b={0};char chunk[8192];size_t n;while((n=fread(chunk,1,sizeof chunk,stdin))!=0)writeb(&b,chunk,n);need(!ferror(stdin)&&b.n&&b.n<INT_MAX,"INPUT");if(b.n&&b.p[b.n-1]=='\n')b.p[--b.n]='\0';struct json_tokener *t=json_tokener_new_ex(128);need(t!=NULL,"ALLOC");json_tokener_set_flags(t,JSON_TOKENER_STRICT|JSON_TOKENER_VALIDATE_UTF8);J *v=json_tokener_parse_ex(t,b.p,(int)b.n);need(v&&json_tokener_get_error(t)==json_tokener_success&&json_tokener_get_parse_end(t)==b.n,"JSON_PARSE");json_tokener_free(t);char *p=canon(v);need(same(b.p,p),"NONCANONICAL_INPUT");free(p);free(b.p);return v;}
void emit(J *j){char *p=canon(j);need(puts(p)>=0,"OUTPUT");free(p);}
