#!/usr/bin/env python3
"""Fresh donor process, exact read-only historical replay. No live journal repair."""
import sys,json,collections
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from ucm.journal import CampaignJournal
from ucm.operation_gateway import validate_operation_history
from uclop.canonical import strict_loads,root
p=Path(sys.argv[2]);ev=CampaignJournal(p/'journal').verify_read_only();counts=collections.Counter();states={}
for x in ev:
 if x['event_type']!='OPERATION_AUTHORIZED':continue
 c=x['payload']['contract'];r=validate_operation_history(operation_id=c['operation_id'],events=ev,expected_issuer_public_key_hex=c['permit']['issuer_public_key_hex'],expected_jurisdiction_root=c['jurisdiction_root'],expected_revocation_registry_root=c['revocation_registry']['revocation_registry_root']);counts[r['state']['state']]+=1;states[c['operation_id']]=r['state']
print(json.dumps({'events':len(ev),'operation_count':len(states),'states':dict(counts),'state_set_root':root(states),'trust_anchor_scope':'SUPPLIED_HISTORICAL_RECORDS_NOT_INDEPENDENT_TRUST_ROOT','authority_effect':'NONE'},sort_keys=True))
