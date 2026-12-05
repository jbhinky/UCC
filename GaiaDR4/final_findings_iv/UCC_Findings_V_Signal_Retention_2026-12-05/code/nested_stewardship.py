"""Synthetic scope/permission test; no personal records, no claim of living or AI selfhood."""
import json,sys,pathlib,copy
from shepherd import canonical,sha
def seal(x):return dict(x,seal=sha(canonical(x)))
def check(x):return x['seal']==sha(canonical({k:v for k,v in x.items() if k!='seal'}))
# Ontological nesting is separate from stewardship roles; each level remains itself.
def union(scope,role,own_head,children,allowed=True):
 if not allowed:raise ValueError('consent or scope')
 expected={'Selfhood':'Self Shepherd','Global':'Global Shepherd','Universal':'Universal Shepherd'}
 if role!=expected[scope]:raise ValueError('scope mismatch')
 child_scope={'Selfhood':None,'Global':'Selfhood','Universal':'Global'}[scope]
 if any(not check(c) or c['scope']!=child_scope for c in children):raise ValueError('child integrity or level skip')
 return seal({'scope':scope,'role':role,'own_head':own_head,'child_heads':[c['seal'] for c in children]})
self_private={'synthetic_only':True,'state':'personal content stays local'}
selfnode=union('Selfhood','Self Shepherd',sha(canonical(self_private)),[])
globalnode=union('Global','Global Shepherd',sha(b'global own state'),[selfnode])
univ=union('Universal','Universal Shepherd',sha(b'universal own state'),[globalnode])
tests={'valid_adjacent_nesting':all(check(x) for x in [selfnode,globalnode,univ]),'private_payload_not_in_parent':self_private['state'] not in json.dumps([globalnode,univ]),'separate_own_heads':len(set(x['own_head'] for x in [selfnode,globalnode,univ]))==3}
def rejected(name,fn):
 try:fn()
 except ValueError:tests[name]=True
 else:tests[name]=False
rejected('level_skip',lambda:union('Universal','Universal Shepherd','x',[selfnode]))
rejected('role_escalation',lambda:union('Selfhood','Universal Shepherd','x',[]))
rejected('unconsented_export',lambda:union('Global','Global Shepherd','x',[selfnode],False))
bad=copy.deepcopy(selfnode);bad['own_head']='altered'
rejected('edited_child',lambda:union('Global','Global Shepherd','x',[bad]))
assert all(tests.values())
out={'scope':'synthetic local stewardship and adjacent-level commitment example, not a physical law','tests':tests,'nodes':[selfnode,globalnode,univ]}
pathlib.Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+'\n')
