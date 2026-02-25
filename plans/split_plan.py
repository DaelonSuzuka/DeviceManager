from copy import deepcopy
import json


# name = 'plans/forward_600w.json'
name = 'plans/forward_1000w.json'

with open(name) as f:
    master = json.loads(f.read())
    
for freq in master['freqs']:
    
    plan = deepcopy(master)
    
    plan['freqs'] = [freq]
    plan['name'] = plan['name'] + '_' + freq
    
    
    parts = name.split('.')
    new_name = ''.join([parts[0], f'_{freq}.', parts[1]])
    
    with open(new_name, 'w') as o:
        o.write(json.dumps(plan, indent=4))