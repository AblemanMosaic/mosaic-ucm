"""Pure projection of trusted Runtime facts. Never consumes client actions or issues a permit."""
from hashlib import sha256
import json
def digest(o):return sha256(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def plan(obs,context):
 if obs.get('receipt')!='BYTES_MATCH':raise ValueError('RECEIVE_FIRST')
 offer=obs['offer']
 fields=('request_id','actor','workspace','deployment','session','generation','profile_id','handler_sha256','limits','dependencies','rollback','jurisdiction')
 if set(context)!=set(fields) or not all(context.values()):raise ValueError('INCOMPLETE_CONTEXT')
 if set(context['dependencies'])!=set(offer['dependencies']) or not all(context['dependencies'].values()):raise ValueError('DEPENDENCY')
 if set(context['limits'])!={'processes','memory_bytes','cpu_ms','wall_ms','disk_bytes','instances'} or any(type(x)!=int or x<=0 for x in context['limits'].values()) or context['limits']['instances']!=1:raise ValueError('LIMITS')
 row=dict(context,application=offer['application'],operation=offer['operation'],edition=offer['edition'],abi=offer['abi'],profile=offer['profile'],offer_sha256=obs['offer_sha256'],payload=offer['artifacts'],revision=obs['revision'],requested=offer['requested'],args=[])
 return json.loads(json.dumps(dict(row,intent=digest(row))))
def project(p,records,observed=None):
 """records are the service's ordered facts normalized by Runtime for ONE request.
 A caller supplying these shapes cannot effect a state change."""
 def show(status,reason,**extras):
  return dict(request_id=p['request_id'],status=status,reason=reason,dispatches=0,authority_effect='NONE',**extras)
 if digest({k:v for k,v in p.items() if k!='intent'})!=p['intent']:return show('HELD','PLAN_DRIFT')
 state='PLANNED';seen={};instance=None;decision=None
 for e in records:
  if e.get('request_id')!=p['request_id'] or e.get('intent')!=p['intent']:return show('HELD','REQUEST_CONFLICT')
  k=e.get('event_id')
  if not k:return show('HELD','MISSING_EVENT_ID')
  if k in seen:
   if seen[k]!=digest(e):return show('HELD','EVENT_CONFLICT')
   continue
  seen[k]=digest(e)
  kind=e.get('kind')
  if state=='PLANNED' and kind=='PENDING':state='PENDING_PERSON_APPROVAL'
  elif state in ('PLANNED','PENDING_PERSON_APPROVAL') and kind in ('DENIED','EXPIRED','REVOKED'):state=kind
  elif state in ('PLANNED','PENDING_PERSON_APPROVAL') and kind=='ADMITTED' and e.get('decision_ref'):
   state='ADMITTED';decision=e['decision_ref']
  elif state=='ADMITTED' and kind=='CLAIMED' and e.get('decision_ref')==decision and e.get('reservation_ref'):state='CLAIMED'
  elif state=='CLAIMED' and kind=='STARTED':
   instance=e.get('instance') or {}
   if any(instance.get(x)!=p[x] for x in ('session','workspace','generation','deployment','profile_id','application')) or instance.get('image')!=p['payload']['product'] or any(type(instance.get(x))!=int or instance[x]<=0 for x in ('pid','created')):return show('HELD','INSTANCE_MISMATCH')
   state='STARTED'
  elif state in ('CLAIMED','STARTED') and kind=='FAILED' and e.get('receipt') and e.get('no_remaining_process') is True:
   state='FAILED';terminal=e['receipt']
  elif state=='STARTED' and kind=='EXITED' and e.get('instance')==instance and e.get('receipt'):
   state='EXITED';terminal=e['receipt']
  else:return show('HELD','ORDER_OR_EVIDENCE')
 if state=='FAILED':return show(state,'EXECUTOR_TERMINAL',receipt=terminal)
 if state=='EXITED':return show(state,'CLOSED_ORIGINAL_INSTANCE',receipt=terminal)
 if state=='CLAIMED':return show('UNCERTAIN','RECOVER_ORIGINAL_ID_ONLY')
 if state!='STARTED':return show(state,'READ_ONLY_NO_LAUNCH')
 if not observed:return show('UNCERTAIN','PROCESS_NOT_OBSERVED')
 if observed.get('instance')!=instance:return show('HELD','STALE_INSTANCE')
 if observed.get('hwnd_owner_verified') is not True or type(observed.get('hwnd'))!=int or observed['hwnd']<=0:return show('PROCESS_ONLY','WINDOW_UNVERIFIED')
 desc=observed.get('descriptor') or {}
 want=dict(pid=instance['pid'],created=instance['created'],hwnd=observed['hwnd'])
 if desc.get('instance')!=want or desc.get('session')!=p['session'] or desc.get('generation')!=p['generation'] or desc.get('application_id')!=p['application'].lower() or type(desc.get('revision'))!=int or desc['revision']<=0 or observed.get('descriptor_current') is not True:return show('WINDOW_OBSERVED','SEMANTICS_UNVERIFIED')
 return show('WINDOW_AND_DESCRIPTOR_OBSERVED','MATCHED',revision=desc['revision'])
