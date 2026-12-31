#ifndef CG3_LOCAL_H
#define CG3_LOCAL_H
#include <json-c/json.h>
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
typedef struct json_object J;
_Noreturn void fail(const char *code);
void need(int ok,const char *code);
J *obj(void); J *ary(void); J *str(const char *s); J *num(int64_t n);
void set(J *j,const char *key,J *v); void add(J *j,J *v); J *ref(J *v);
J *get(J *j,const char *key); J *opt(J *j,const char *key); J *at(J *j,size_t i);
size_t len(J *j); const char *s(J *j); int64_t integer(J *j); uint32_t u(J *j,uint32_t max);
int eq(J *a,J *b); int same(const char *a,const char *b);
char **keys(J *j,size_t *n); void free_keys(char **k); J *copy(J *j);
char *canon(J *j); void digest(J *j,char out[65]); void digest_without(J *j,const char *k,char out[65]);
void verify_root(J *j,const char *key,const char *pin);
J *read_input(void); void emit(J *j);
J *numeric_receipt(J *doc,J *request);
#endif
