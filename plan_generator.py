from itertools import product
import json

freqs = [
    # '01800000',
    # '03500000',
    # '07000000',
    '10100000',
    '14000000',
    '18068000',
    # '21000000',
    # '24890000',
    # '28000000',
    # '50000000',
]

powers = [
    '005',
    '010',
    # '015',
    '020',
    # '025',
    '030',
    # '035',
    # '040',
    '050',
    # '060',
    # '070',
    # '080',
    # '090',
    '100',
    # '110',
    # '120',
    # '130',
    # '140',
    # '150',
    # '160',
    # '170',
    # '180',
    # '190',
    # '200',
]


ants = [
    1,
    # 2,
    # 3,
]


points = []

for p in product(ants, freqs, powers):
    points.append(
        {
            'ant': p[0],
            'freq': p[1],
            'power': p[2],
        }
    )

print(f'points: {len(points)}')

# name = 'forward'
# name = 'forward_attenuated'
# name = 'reverse'
name = 'test'

plan = {
    'name': name,
    'size': len(points),
    'freqs': freqs, 
    'powers': powers,
    'ants': ants,
    'points': points,
}

with open(f'plans/{name}.json', 'w') as f:
    json.dump(plan, f, indent=4)


from datetime import datetime


print(f'{datetime.now()}')