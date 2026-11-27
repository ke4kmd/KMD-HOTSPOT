"""Explicit provider numbering rules; never guess from a network name."""
import re

def prefix(value, width=6):
    value=str(value)
    if not re.fullmatch(r'[0-9]{0,%d}' % width,value):
        raise ValueError('Prefix must contain only digits (or be blank)')
    return value

def encode(number, p='', limit=16777215):
    number=str(number)
    if not re.fullmatch(r'[0-9]+',number): raise ValueError('Destination must be numeric')
    result=int(prefix(p)+str(int(number)))
    if not 1 <= result <= limit: raise ValueError('Encoded destination outside protocol range')
    return str(result)

def route_numbers(profile, route):
    # Legacy explicit routes keep their existing numbers.
    if not route.get('automatic_prefix'): return str(route['rf_tg']),str(route['network_tg'])
    n=route['network_tg']
    return encode(n,profile.get('rf_prefix','')),encode(n,profile.get('network_prefix',''))
