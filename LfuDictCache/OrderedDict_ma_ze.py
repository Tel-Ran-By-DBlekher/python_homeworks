from collections import OrderedDict

x = {'d': 4, 'b': 2, 'c': 3, 'd': 4}
x['e'] = 5
for k, v in x.items():
    print(k, v)

print("d:")
d = [('d',4), ('b', 2), ('c', 3), ('d', 4)]
d.append(('e', 5))
for k, v in d:
    print(k, v)

print("o:")
od = OrderedDict([('d',4), ('b', 2), ('c', 3), ('d', 4)])

for k, v in od.items():
    print(k, v)

