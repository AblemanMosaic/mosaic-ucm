/* R4 search, using R2 ordered matcher and R3 numerical/invariant checks.
 * No new semantic rule: preserve full labeled augmented state, all holds and
 * the reference's rule scan / partial matching work accounting. */
typedef struct {cg2_graph *g;uint64_t active;uint32_t parent,depth;cg2_action via;J *state;char root[65];int owned;} SearchState;
static J *action_json(Program *p,const cg2_action *a){J *v=obj(),*m=obj();set(v,"rule",str(p->rules[a->rule]));for(uint32_t k=0;k<a->nv;k++)set(m,p->r[a->rule].slot[k],str(p->names[a->ids[k]]));set(v,"match",m);return v;}
static const char *guard_reason(Program *p,J *certs,uint32_t r){J *cert=opt(certs,p->rules[r]);if(!cert)return "OK";J *res=get(cert,"result");const char *st=s(get(res,"standing"));if(!same(st,"EXACT")&&!same(st,"ENCLOSURE"))return "GUARD_UNRESOLVED";return integer(get(res,"sign"))==integer(get(get(get(p->e,"guards"),p->rules[r]),"sign"))?"OK":"GUARD_EXCLUDED";}
static J *search_prepared(Program *prepared,J *q,J *certs,const char *exe_pin,int early,int topology,int specialize){
 /* Borrow immutable preparation; R2 scratch is sequentially reused, never concurrent. */
 Program p=*prepared;char h[65];uint32_t gt=required_idx(p.types,p.nt,s(get(q,"goal_type"))),limit=u(get(get(p.m,"limits"),"states"),CG2_MAX_STATES);need(limit>0,"STATE_LIMIT");
 SearchState *ss=alloc(limit,sizeof *ss);cg2_action *matches_=alloc((size_t)p.work+1,sizeof *matches_);J *edges=ary(),*holds=obj();uint32_t n=1,work=0,found=CG2_NONE,cuts=0;ss[0].g=p.initial;ss[0].active=p.active;ss[0].state=state_json(&p,p.initial,p.active);digest(ss[0].state,ss[0].root);
 for(uint32_t i=0;i<n;i++){
  SearchState *cur=&ss[i];if(found==CG2_NONE&&goal(&p,cur->g,gt)){found=i;if(early){cuts|=1u;break;}}
  int terminal=halt(&p,cur->g);if(cur->depth>=p.steps){if(!terminal)cuts|=8u;continue;}if(terminal)continue;
  for(uint32_t ri=0;ri<p.nr;ri++){
   if(!(cur->active&(UINT64_C(1)<<ri)))continue;
   if(work==p.work){cuts|=2u;break;}work++;
   cg2_match_report report={0};graph_status(cg2_match(p.ctx,cur->g,ri,p.work-work,1u,matches_,(size_t)p.work+1,&report));work+=report.used;
   for(uint32_t k=0;k<report.count;k++){
    cg2_action *a=&matches_[k];cg2_graph *g=NULL;uint64_t active=cur->active;uint32_t fresh[CG2_MAX_VARS]={0};const char *reason="OK";int borrowed=0;
    if(specialize&&identity_rule(&p.r[ri])){active=p.r[ri].spec.has_edit?p.r[ri].spec.edit:active;if(active&~p.ceiling)reason="EDIT_EXCEEDS_CEILING";else{g=cur->g;borrowed=1;}}
    else reason=step_reason(cg2_step(p.ctx,cur->g,cur->active,a,&g,&active,fresh,CG2_MAX_VARS));
    if(same(reason,"OK")&&p.counter){J *graph=graph_json(&p,g);const char *why=counter_check(&p,graph);if(why)reason=why;json_object_put(graph);}
    if(same(reason,"OK"))reason=guard_reason(&p,certs,ri);
    if(!same(reason,"OK")){J *v=opt(holds,reason);set(holds,reason,num(v?integer(v)+1:1));if(g&&!borrowed)cg2_graph_free(g);continue;}
    J *state=NULL;uint32_t j=0;if(borrowed&&active==cur->active)j=i;else{state=state_json(&p,g,active);digest(state,h);while(j<n&&!same(h,ss[j].root))j++;}
    if(j==n){if(n==limit){cuts|=4u;json_object_put(state);if(!borrowed)cg2_graph_free(g);continue;}ss[j].g=g;ss[j].owned=!borrowed;ss[j].active=active;ss[j].parent=i;ss[j].depth=cur->depth+1;ss[j].via=*a;ss[j].state=state;memcpy(ss[j].root,h,65);n++;}
    else {if(state){need(eq(state,ss[j].state),"STATE_ROOT_COLLISION");json_object_put(state);}if(!borrowed)cg2_graph_free(g);}
    J *edge=ary();add(edge,num(i));add(edge,num(j));add(edge,action_json(&p,a));add(edges,edge);
   }
   if(!report.complete){cuts|=2u;break;}
  }
  if(cuts&2u)break;
 }
 J *out=obj(),*states=ary(),*cut=ary();const char *cutnames[]={"GOAL_EARLY_STOP","MATCH_BUDGET","STATE_BUDGET","STEP_BUDGET"};for(unsigned i=0;i<4;i++)if(cuts&(1u<<i))add(cut,str(cutnames[i]));
 for(uint32_t i=0;i<n;i++){J *row=obj(),*types=ary();const cg2_node *ns;const cg2_edge *es;size_t nn,ne;graph_status(cg2_graph_view(ss[i].g,&ns,&nn,&es,&ne));int seen[CG2_MAX_TYPES]={0};for(size_t k=0;k<nn;k++)seen[ns[k].type]=1;for(size_t k=0;k<p.nt;k++)if(seen[k])add(types,str(p.types[k]));set(row,"root",str(ss[i].root));set(row,"types",types);set(row,"active",ref(get(ss[i].state,"active")));set(row,"ceiling",ref(get(ss[i].state,"ceiling")));set(row,"epoch",ref(get(ss[i].state,"epoch")));add(states,row);}
 set(out,"executable_root",str(exe_pin));set(out,"complete",json_object_new_boolean(!cuts));set(out,"cutoffs",cut);set(out,"match_work",num(work));set(out,"held_candidates",holds);set(out,"states",states);set(out,"edges",edges);set(out,"goal_index",found==CG2_NONE?NULL:num(found));set(out,"standing",str(found!=CG2_NONE?"GOAL_FOUND":cuts?"INCOMPLETE":"NO_PATH_IN_DECLARED_GRAPH"));set(out,"authority_effect",str("NONE"));
 if(found==CG2_NONE){set(out,"actions",NULL);set(out,"plan",NULL);}else{uint32_t path[CG2_MAX_STATES],depth=ss[found].depth,at_=found;for(uint32_t k=depth;k>0;k--){path[k-1]=at_;at_=ss[at_].parent;}J *acts=ary(),*rules_=ary(),*plan=obj();for(uint32_t k=0;k<depth;k++){cg2_action *a=&ss[path[k]].via;add(acts,action_json(&p,a));add(rules_,str(p.rules[a->rule]));}set(plan,"schema",str("mosaic.cgre.planning-ir.v0.1"));set(plan,"model_root",ref(get(get(p.e,"projection"),"model_root")));set(plan,"goal_type",str(p.types[gt]));set(plan,"candidate_rules",rules_);set(plan,"status",str("PROPOSED"));set(plan,"authority_effect",str("NONE"));set(out,"actions",acts);set(out,"plan",plan);}
 if(topology){uint8_t *reach=alloc((size_t)n*n,1);for(uint32_t i=0;i<n;i++)reach[(size_t)i*n+i]=1;for(size_t i=0;i<len(edges);i++){J *e=at(edges,i);reach[(size_t)u(at(e,0),n-1)*n+u(at(e,1),n-1)]=1;}for(uint32_t k=0;k<n;k++)for(uint32_t i=0;i<n;i++)if(reach[(size_t)i*n+k])for(uint32_t j=0;j<n;j++)if(reach[(size_t)k*n+j])reach[(size_t)i*n+j]=1;J *opens=ary();for(uint32_t i=0;i<n;i++){J *row=ary();for(uint32_t j=0;j<n;j++)if(reach[(size_t)i*n+j])add(row,num(j));add(opens,row);}free(reach);set(out,"minimal_open_sets",opens);set(out,"topology_scope",str("WITNESSED_AUGMENTED_GRAPH"));}
 for(uint32_t i=0;i<n;i++){json_object_put(ss[i].state);if(ss[i].owned)cg2_graph_free(ss[i].g);}free(ss);free(matches_);return out;
}

static J *search_run(J *q,const char *exe_pin,const char *req_pin,int early,int topology,int specialize){
 char h[65];digest(q,h);need(same(h,req_pin),"REQUEST_PIN");Program p={0};prepare(&p,q,exe_pin);J *certs=guards(&p);J *out=search_prepared(&p,q,certs,exe_pin,early,topology,specialize);json_object_put(certs);cleanup(&p);return out;
}
static J *search_repeat(J *in,const char *exe_pin,const char *req_pin,int specialize){
 char h[65];digest(in,h);need(same(h,req_pin)&&len(in)==2,"REPEAT_REQUEST_PIN");J *q=get(in,"request");uint32_t reps=u(get(in,"repetitions"),16);need(reps>0,"REPEAT_LIMIT");Program p={0};prepare(&p,q,exe_pin);J *certs=guards(&p),*results=ary(),*out=obj();
 for(uint32_t i=0;i<reps;i++)add(results,search_prepared(&p,q,certs,exe_pin,0,0,specialize));
 set(out,"schema",str("mosaic.cgre.r4.prepared-search-series.v1"));set(out,"request_root",str(req_pin));set(out,"repetitions",num(reps));set(out,"results",results);set(out,"authority_effect",str("NONE"));json_object_put(certs);cleanup(&p);return out;
}
