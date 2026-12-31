/* Proposed GPL-compatible GCC plugin, review/build pending. Do not auto-load.
   Narrow transformation: scalar unsigned 32-bit SSA add of xor and shifted and.
   SPDX-License-Identifier: GPL-3.0-or-later */
#include "gcc-plugin.h"
#include "plugin-version.h"
#include "tree.h"
#include "tree-pass.h"
#include "context.h"
#include "function.h"
#include "basic-block.h"
#include "gimple.h"
#include "gimple-iterator.h"
#include "gimple-ssa.h"
#include "tree-ssa-operands.h"
#include "ssa-iterators.h"
#include "options.h"
#include <cstdio>

int plugin_is_GPL_compatible;
namespace {
static bool unsigned32(tree t) {
    return t && TREE_CODE(t)==INTEGER_TYPE && TYPE_UNSIGNED(t) && TYPE_PRECISION(t)==32;
}
static gassign *definition(tree v, enum tree_code op, tree type) {
    if (!v || TREE_CODE(v)!=SSA_NAME || TREE_TYPE(v)!=type || SSA_NAME_OCCURS_IN_ABNORMAL_PHI(v)) return nullptr;
    gimple *stmt=SSA_NAME_DEF_STMT(v);
    if (!stmt || !is_gimple_assign(stmt)) return nullptr;
    gassign *a=as_a<gassign *>(stmt);
    if (gimple_assign_rhs_code(a)!=op || gimple_has_volatile_ops(a)) return nullptr;
    return a;
}
static bool same_ssa(tree v,tree type) {
    return v && TREE_CODE(v)==SSA_NAME && TREE_TYPE(v)==type && !SSA_NAME_OCCURS_IN_ABNORMAL_PHI(v);
}
static bool match(tree xv,tree sv,tree type,tree &a,tree &b) {
    gassign *x=definition(xv,BIT_XOR_EXPR,type);
    gassign *s=definition(sv,LSHIFT_EXPR,type);
    if (!x || !s || !has_single_use(xv) || !has_single_use(sv)) return false;
    tree shift=gimple_assign_rhs2(s);
    if (!shift || TREE_CODE(shift)!=INTEGER_CST || !integer_onep(shift)) return false;
    tree av=gimple_assign_rhs1(s);
    gassign *n=definition(av,BIT_AND_EXPR,type);
    if (!n || !has_single_use(av)) return false;
    a=gimple_assign_rhs1(x);b=gimple_assign_rhs2(x);
    if (!same_ssa(a,type) || !same_ssa(b,type)) return false;
    tree c=gimple_assign_rhs1(n),d=gimple_assign_rhs2(n);
    return (a==c && b==d) || (a==d && b==c);
}
const pass_data data={GIMPLE_PASS,"mosaic_carry",OPTGROUP_NONE,TV_NONE,PROP_ssa,0,0,0,0};
class mosaic_pass : public gimple_opt_pass {
public:
    explicit mosaic_pass(gcc::context *ctx):gimple_opt_pass(data,ctx) {}
    bool gate(function *) override { return optimize > 0; }
    unsigned int execute(function *fn) override {
        basic_block bb;unsigned count=0;
        FOR_EACH_BB_FN(bb,fn) {
            for (gimple_stmt_iterator it=gsi_start_bb(bb);!gsi_end_p(it);gsi_next(&it)) {
                gimple *st=gsi_stmt(it);if (!is_gimple_assign(st)) continue;
                gassign *p=as_a<gassign *>(st);
                if (gimple_assign_rhs_code(p)!=PLUS_EXPR || gimple_has_volatile_ops(p)) continue;
                tree lhs=gimple_assign_lhs(p);if (!lhs || TREE_CODE(lhs)!=SSA_NAME || SSA_NAME_OCCURS_IN_ABNORMAL_PHI(lhs)) continue;
                tree type=TREE_TYPE(lhs);if (!unsigned32(type)) continue;
                tree a=nullptr,b=nullptr,x=gimple_assign_rhs1(p),y=gimple_assign_rhs2(p);
                if (!match(x,y,type,a,b) && !match(y,x,type,a,b)) continue;
                // Both old and new RHS are binary assignments. Keep the existing SSA lhs.
                // Do not erase definitions; GCC's normal DCE may remove unused pure ones.
                gimple_assign_set_rhs_code(p,PLUS_EXPR);
                gimple_assign_set_rhs1(p,a);gimple_assign_set_rhs2(p,b);update_stmt(p);++count;
            }
        }
        if (count) std::fprintf(stderr,"MCCT_PLUGIN_CARRY count=%u\n",count);
        return 0;
    }
};
}
int plugin_init(plugin_name_args *info,plugin_gcc_version *version) {
    if (!plugin_default_version_check(version,&gcc_version)) return 1;
    if (info->argc!=0) return 1;
    struct register_pass_info pass_info;
    pass_info.pass=new mosaic_pass(g);pass_info.reference_pass_name="ssa";
    pass_info.ref_pass_instance_number=1;pass_info.pos_op=PASS_POS_INSERT_AFTER;
    register_callback(info->base_name,PLUGIN_PASS_MANAGER_SETUP,nullptr,&pass_info);
    return 0;
}
