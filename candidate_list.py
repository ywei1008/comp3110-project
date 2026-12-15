import hashlib
import re

BITS=64

def tokenize(text):
    #split line into separate word tokens
    return re.findall(r'\w+', text)

def hash_token(token):
    #turn token into 64-bit num (same result every run)
    return int(hashlib.md5(token.encode()).hexdigest(), 16) & ((1 << BITS) - 1)

def hamming(a, b):
    #count how many bits differ between fingerprints a & b
    return bin(a ^ b).count("1")    # a ^ b = XOR; marks differing bits

def sim_hash(text):
    totals = [0] * BITS  #one vote counter per bit position

    for token in tokenize(text):
        h = hash_token(token)   #hash the token
        for i in range(BITS):
            if (h >> i) & 1 == 1: #if bit i of h is 1
                totals[i] += 1
            else:                 #if bit i of h is 0
                totals[i] -= 1

    fingerprint = 0
    for i in range(BITS):
        if totals[i] > 0:
            fingerprint |= (1 << i) #set bit i of fingerprint to 1

    return fingerprint

if __name__ == "__main__":
    #just some testing
    old = "if is_ipv4_address(ip):"                      # old 652
    new = "if is_ipv4_address(parsed.hostname):"         # new 733
    other = "DEFAULT_PORTS = {'http': 80, 'https': 443}" # new 42, unrelated

    print("similar:  ", hamming(sim_hash(old), sim_hash(new)))
    print("unrelated:", hamming(sim_hash(old), sim_hash(other)))