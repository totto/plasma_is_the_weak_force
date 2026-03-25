"""
V5: The wave structure is wave_record.wave['wave']['wave_header'] / ['wData'].
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import igor2.packed as igor_packed
import pickle
from collections import defaultdict

filepath = 'C:/Users/selin/pegasus_hmode_elm.pxp'

with open(filepath, 'rb') as f:
    records = igor_packed.load(f)

root = records[1]['root']

all_waves = {}

def walk(obj, path=""):
    if hasattr(obj, 'wave'):
        w = obj.wave  # dict with 'version' and 'wave'
        if isinstance(w, dict) and 'wave' in w:
            inner = w['wave']  # the actual wave dict
            wh = inner.get('wave_header', {})
            wd = inner.get('wData', None)
            name = wh.get('bname', b'').decode('utf-8', errors='replace').rstrip('\x00')
            if wd is not None:
                arr = np.array(wd)
                sfA = wh.get('sfA', [0]*4)
                sfB = wh.get('sfB', [0]*4)
                dunits = inner.get('data_units', [b''])[0] if inner.get('data_units') else b''
                if isinstance(dunits, bytes):
                    dunits = dunits.decode('utf-8', errors='replace').rstrip('\x00')
                dimunits = inner.get('dimension_units', [b''])[0] if inner.get('dimension_units') else b''
                if isinstance(dimunits, bytes):
                    dimunits = dimunits.decode('utf-8', errors='replace').rstrip('\x00')

                all_waves[path] = {
                    'name': name,
                    'data': arr,
                    'sfA': sfA,
                    'sfB': sfB,
                    'data_units': dunits,
                    'dim_units': dimunits,
                }
    elif isinstance(obj, dict):
        for k, v in obj.items():
            k_str = k.decode('utf-8', errors='replace') if isinstance(k, bytes) else str(k)
            walk(v, f"{path}/{k_str}" if path else k_str)

walk(root)

print(f"Total waves extracted: {len(all_waves)}")

# Group by figure
by_fig = defaultdict(list)
for path, w in sorted(all_waves.items()):
    parts = path.split('/')
    fig = parts[0] if parts else 'root'
    by_fig[fig].append((path, w))

print("\n" + "=" * 80)
print("ALL WAVES BY FIGURE")
print("=" * 80)

for fig in sorted(by_fig.keys()):
    print(f"\n--- {fig} ({len(by_fig[fig])} waves) ---")
    for path, w in by_fig[fig]:
        d = w['data']
        short = '/'.join(path.split('/')[1:])
        dunits = w.get('data_units', '')
        sfA = w['sfA']
        sfB = w['sfB']
        try:
            if d.size > 0 and np.issubdtype(d.dtype, np.number):
                print(f"  {short:55s} {str(d.shape):12s} [{np.nanmin(d):.4g}, {np.nanmax(d):.4g}] "
                      f"{dunits}  x0={sfB[0]:.4g} dx={sfA[0]:.6g}")
            elif d.size > 0:
                print(f"  {short:55s} {str(d.shape):12s} dtype={d.dtype}")
        except Exception as ex:
            print(f"  {short:55s} {str(d.shape):12s} err: {ex}")

# ============================================================
# KEY SIGNALS
# ============================================================
print("\n" + "=" * 80)
print("KEY SIGNALS FOR RATIO-OF-3 TESTS")
print("=" * 80)

key_pats = ['h_alpha', 'halpha', 'pe_hmode', 'pe_lmode', 'pe_ped', 'fit_pe',
            'diamag', 'ip_neg', 'nel_bar', 'nebar', 'p_in', 'p_oh', 'p_lh', 'pthr',
            'elm', 'stored', 'beta', 'tau_e', 'q95', 'kappa', 'power', 'plasma']

found = {}
for path, w in all_waves.items():
    pl = path.lower()
    for pat in key_pats:
        if pat in pl:
            found[path] = w
            break

for path in sorted(found.keys()):
    w = found[path]
    d = w['data']
    sfA = w['sfA']
    sfB = w['sfB']
    try:
        n_pts = d.shape[0] if len(d.shape) > 0 else 1
        x_start = sfB[0]
        x_end = sfB[0] + sfA[0] * (n_pts - 1) if sfA[0] != 0 else 0

        print(f"\n  {path}")
        print(f"    name='{w['name']}', shape={d.shape}, units='{w['data_units']}'")
        print(f"    range=[{np.nanmin(d):.6g}, {np.nanmax(d):.6g}]")
        print(f"    x-axis: start={x_start:.6g}, end={x_end:.6g}, dx={sfA[0]:.6g}")
        if d.size < 30:
            print(f"    data={d}")
    except:
        pass

# Save
pickle.dump(all_waves, open('C:/Users/selin/merkabit_results/data_exploration/pegasus_waves.pkl', 'wb'))
print(f"\nSaved {len(all_waves)} waves to pegasus_waves.pkl")
