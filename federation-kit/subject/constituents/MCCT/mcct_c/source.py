"""Offline GCC source identity gate and explicit build-plan projection.
Does not acquire dependencies, execute configure/make, or confer build authority.
"""
from pathlib import Path
import re,shutil,subprocess
from mcct_common import ROOT,BOUNDARY,sha,read as load,file_identity,env,Refused
from mcct.model import root,Held

def plan(lane,workspace,jobs=2):
    if type(jobs)!=int or not 1<=jobs<=16:raise Refused('JOB_BUDGET')
    w=Path(workspace).resolve();src=w/'source'/'gcc-16.2.0';build=w/'build'/lane;prefix=w/'prefix'/lane
    common=['--disable-nls','--disable-multilib','--prefix='+str(prefix)]
    if lane=='native-x86_64':
        cfg=['--enable-languages=c,c++','--enable-bootstrap',*common];steps=[['make','-j'+str(jobs),'bootstrap'],['make','-k','check'],['make','install']];target='x86_64 native GNU/Linux'
        prereqs=['host C/C++ compiler','GMP, MPFR, MPC development headers/libraries','GNU make, binutils, POSIX shell, awk, Perl, DejaGnu/Expect/Tcl for tests','native libc development/sysroot and runtime dependencies','pinned environment and compiler/assembler/linker identities']
    else:
        targets={'riscv32':('riscv32-unknown-elf',['--with-arch=rv32i','--with-abi=ilp32','--with-isa-spec=20191213']),'riscv64':('riscv64-unknown-elf',['--with-arch=rv64i','--with-abi=lp64','--with-isa-spec=20191213']),'aarch64':('aarch64-linux-gnu',['--with-arch=armv8-a','--with-abi=lp64'])}
        if lane not in targets:raise Refused('UNKNOWN_LANE')
        target,extra=targets[lane];cfg=['--target='+target,'--enable-languages=c','--disable-bootstrap','--without-headers','--disable-shared','--disable-threads',*extra,*common];steps=[['make','-j'+str(jobs),'all-gcc'],['make','install-gcc']]
        prereqs=['pinned native compiler and build dependency closure',f'pinned {target}-as and {target}-ld on PATH (target binutils)', 'GMP, MPFR, MPC development dependencies','object-only target: no target libc, no libgcc build, no link/run promise; helper relocations remain unresolved']
    body={'schema':'mosaic.mcct.c.source-build-plan.v1','lane':lane,'target':target,'source_directory':str(src),'build_directory':str(build),'install_prefix':str(prefix),'commands':[{'cwd':str(build),'argv':[str(src/'configure'),*cfg]}]+[{'cwd':str(build),'argv':cmd} for cmd in steps],'prerequisites':prereqs,'gates':['EXACT_ARCHIVE_BYTES','DETACHED_SIGNATURE_VALID_PINNED_SIGNER','SOURCE_EXTRACTION_IN_NEW_WORKSPACE','DEPENDENCY_CLOSURE_BOUND_BY_OPERATOR','EXPLICIT_BUILD_AUTHORIZATION','SOURCE_BASELINE_CLEAN_BUILD_AND_INDEPENDENT_TEST_REVIEW'],'status':'HELD_PLAN_NOT_EXECUTED','nonclaims':['NOT_A_BOOTSTRAP_RECEIPT','NOT_REPRODUCIBLE_TOOLCHAIN_BUILD','NOT_RELEASE'],**BOUNDARY}
    return {**body,'plan_root':root(body)}

def verify_release(archive,signature,keyring,keyring_sha256,signer):
    lock=load(ROOT/'spec/gcc-source-lock.json');archive=Path(archive).resolve();signature=Path(signature).resolve();keyring=Path(keyring).resolve()
    if not all(p.is_file() for p in (archive,signature,keyring)):raise Held('SOURCE_SIGNATURE_OR_KEYRING_MISSING')
    signer=signer.upper();
    if not re.fullmatch('[0-9A-F]{40}|[0-9A-F]{64}',signer):raise Refused('SIGNER_FINGERPRINT_REQUIRED')
    if sha(archive,'sha512')!=lock['archive']['expected_sha512'] or sha(signature,'sha512')!=lock['signature']['expected_sha512']:raise Refused('RELEASE_CHECKSUM_MISMATCH')
    if sha(keyring)!=keyring_sha256:raise Refused('KEYRING_PIN_MISMATCH')
    gpgv=shutil.which('gpgv')
    if not gpgv:raise Held('GPGV_UNAVAILABLE')
    r=subprocess.run([gpgv,'--status-fd','1','--keyring',str(keyring),str(signature),str(archive)],capture_output=True,env=env(),timeout=120)
    valids=[line.split()[2:] for line in r.stdout.decode(errors='replace').splitlines() if line.startswith('[GNUPG:] VALIDSIG ')]
    # Require exactly one VALIDSIG and match the signing or primary key fingerprint.
    if r.returncode or len(valids)!=1 or not valids[0] or signer not in (valids[0][0],valids[0][-1]):raise Refused('SIGNATURE_OR_AUTHORIZED_SIGNER_MISMATCH')
    body={'schema':'mosaic.mcct.c.source-input-witness.v1','archive_sha256':sha(archive),'archive_sha512':sha(archive,'sha512'),'signature_sha512':sha(signature,'sha512'),'keyring_sha256':sha(keyring),'operator_supplied_signer':signer,'gpgv':file_identity(gpgv),'gpgv_status':r.stdout.decode(errors='replace'),'gpgv_diagnostics':r.stderr.decode(errors='replace'),'status':'MATCHES_PIN_AND_OPERATOR_SIGNER','nonclaims':['NOT_AUTHORITY_TO_BUILD','NO_DEPENDENCY_CLOSURE','NO_BUILD','NO_RELEASE'],**BOUNDARY}
    return {**body,'receipt_root':root(body)}
