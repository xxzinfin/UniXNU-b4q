"""Regression tests for the conclusions in source-findings.md, not a deployment test."""
import csv,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
if not __debug__:raise SystemExit('Run without -O')
base=Path('build/dp/checks')
def read(fn):
    with (base/fn).open() as f:return list(csv.DictReader(f,delimiter='\t'))
imports=read('abi-evidence.tsv')
new={r['symbol'] for r in imports if r['group']=='DP-added'}
assert len(imports)==766 and len(new)==19 and sum(r['provider']=='GKI' for r in imports)==685
assert sum(r['stock_consumers']=='0' for r in imports)==5
assert '| B 组全部 | 766 | 761 | 766 | 766 |' in (base/'providers.md').read_text()
exp=read('export-audit.tsv')
b=[r for r in exp if r['group']=='B']
for rows in [b,[r for r in exp if r['group']=='A']]:
    for m,num in [('msm_drm',53),('usb_typec_manager',7)]:
        assert len([r for r in rows if r['module']==m and r['result']=='match'])==num
assert {r['interface'] for r in b if r['result']!='match'}=={'secdp_pdic_reset_cb','secdp_wait_for_disconnect_complete'}
assert {r['interface'] for r in b if r['result']=='match'} & new=={'manager_notifier_register'}
dwc=read('dwc3-core.tsv')
assert {r['symbol'] for r in dwc if r['result']=='differs'}=={'dwc3_msm_set_dp_mode','dwc3_msm_release_ss_lane'}
assert not ({r['symbol'] for r in dwc if r['result']=='differs'} & {r['symbol'] for r in imports})
assert {r['symbol'] for r in dwc if r['result']=='match'} & new=={'dwc3_msm_set_dp_mode_for_ss'}
matches={line.split('|')[1].strip() for line in (base/'provider-check.md').read_text().splitlines() if '| 吻合 |' in line}
assert len(matches)==17 and new-matches=={'manager_notifier_register','dwc3_msm_set_dp_mode_for_ss'}
assert sum('(differs)' in line for line in (base/'declarations.md').read_text().splitlines())==11
print('PASS: targeted provider version comparisons 19/19, original exports 60/60. No runtime test.')
