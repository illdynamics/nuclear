"""Verify the current checkout against its completed certification evidence."""
import json
import os
from pathlib import Path
import sys
from evidence import validate, snapshot, digest, require

folder=Path(sys.argv[1])
report=json.loads((folder/'certification.json').read_text())
run_id=os.environ.get('NUCLEAR_RUN_ID') or (folder/'run-id').read_text().strip()
validate(report,snapshot(),folder,run_id)
archive=Path('dist','NUCLEAR-v'+report['version']+'.zip')
require(digest(archive.read_bytes())==report['archive_sha256'],'archive drift')
print('Source, gate logs, trial counts and archive match',run_id)
