"""Known-fixture verification through real Docker; not an AI performance test."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.core import attempt
for case in ('mean-empty','slug-whitespace','chunk-tail'):
    result=attempt(case,'fixed','docker')
    if result['status']!='ready_for_review':raise SystemExit(case+': '+result.get('error',result['status']))
    print(case+': four real Docker checks passed')
