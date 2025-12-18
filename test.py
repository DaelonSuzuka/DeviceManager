from itertools import product

# C = range(1 << 6)
# L = range(1 << 5)
# Z = [0, 1]

# relays = len(list(product(Z, C, L)))

# time_per_sample = 0.15

# seconds = relays * time_per_sample
# hours = seconds / 3600

# print(f'{relays=} {seconds=} {hours=}')


plan = {
    'cap_min': 0,
    'cap_max': 1 << 7,
    'cap_step': 2,
    'ind_min': 0,
    'ind_max': 1 << 7,
    'ind_step': 2,
    'z_0': True,
    'z_1': True,
}

print(plan)

caps = range(plan['cap_min'], plan['cap_max'], plan['cap_step'])
inds = range(plan['ind_min'], plan['ind_max'], plan['ind_step'])
z = []
if plan['z_0']:
    z.append(0)
if plan['z_1']:
    z.append(1)


total = len(list(product(z, caps, inds)))


print(total)
