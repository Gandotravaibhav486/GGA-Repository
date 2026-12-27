"""Run a Python script with every connection to another machine refused.

    python offline/netguard.py upstream/poe-world/run.py --config-name=pong_agent ...

Kaggle already switches the network off. This makes the same promise testable anywhere: a forgotten
download or API call fails loudly instead of quietly working on a connected machine. It guards this
Python process, not programs that the script starts.
"""
import ipaddress
import os
import runpy
import socket
import sys


class NetworkBlocked(RuntimeError):
    """Not an OSError, so ordinary retry code does not swallow it as a passing network fault."""


def is_local(host):
    if host in (None, '', 'localhost', b'localhost'):
        return True
    try:
        return ipaddress.ip_address(host.decode() if isinstance(host, bytes) else host).is_loopback
    except ValueError:
        return False


def install():
    real = {n: getattr(socket.socket, n) for n in ('connect', 'connect_ex', 'sendto')}
    real_lookup = socket.getaddrinfo

    def check(host):
        if not is_local(host):
            raise NetworkBlocked(f'blocked a connection to {host!r}: this project runs offline')

    def guarded(name):
        def call(self, *args):
            if self.family in (socket.AF_INET, socket.AF_INET6):
                check(args[-1][0])
            return real[name](self, *args)
        return call

    for name in real:
        setattr(socket.socket, name, guarded(name))

    def lookup(host, *args, **kwargs):
        check(host)
        return real_lookup(host, *args, **kwargs)

    socket.getaddrinfo = lookup


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.argv = sys.argv[1:]
    sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
    install()
    runpy.run_path(sys.argv[0], run_name='__main__')
