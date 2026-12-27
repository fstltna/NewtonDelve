#!/usr/bin/env python3
"""Puts src/ together as NewtonDelve.ns (Unix line ends) and NewtonDelve.f (Mac line ends, for NTK)."""
import os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = ''.join(open(root + '/src/%s.ns' % f).read().rstrip('\n') + '\n\n' for f in 'views data tiles sounds'.split())
t += ''.join(open(root + '/src/base%d.ns' % i).read().rstrip('\n') + '\n\n' for i in (1, 2, 3, 4))
assert t.isascii() and '\r' not in t and '\t' not in t
open(root + '/NewtonDelve.ns', 'w').write(t); open(root + '/NewtonDelve.f', 'w', newline='').write(t.replace('\n', '\r'))
print('NewtonDelve.ns', len(t), 'bytes')
