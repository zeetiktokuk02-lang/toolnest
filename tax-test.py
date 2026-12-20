# Pakistan salary tax 2026-27 (Finance Act 2026) slab test
# slabs: [lower_bound, base_tax_at_bound, rate_above_bound]
SLABS=[[0,0,0],[600000,0,0.01],[1200000,6000,0.11],[2200000,116000,0.20],
       [3200000,316000,0.25],[4100000,541000,0.29],[5600000,976000,0.32],
       [7000000,1424000,0.35]]
def tax(income):
    s=[x for x in SLABS if income>x[0]][-1]
    return s[1]+(income-s[0])*s[2]
cases={600000:0,1200000:6000,2200000:116000,3200000:316000,4100000:541000,
       4800000:744000,5600000:976000,7000000:1424000,8400000:1914000,12000000:3174000}
for inc,exp in cases.items():
    got=tax(inc); assert got==exp,(inc,got,exp); print(f"{inc:>10,} -> {got:,.0f} OK")
# continuity at 3.2m: previous slab must reach exactly the 316,000 base
assert 116000+(3200000-2200000)*0.20==316000
print("3.2m-4.1m slab base = Rs 316,000 verified (not 346,000; that is 2025-26)")
