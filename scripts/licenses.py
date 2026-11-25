"""Collect the notices shipped by our pinned native engine. Build-time only."""
from pathlib import Path
import shutil
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
engine=ROOT/'local/upstream';target=ROOT/'licenses'
for source,destination in [(engine/'LICENSE.md',target/'engine/LICENSE.md'),
        (engine/'luau/LICENSE.txt',target/'luau/LICENSE.txt'),(engine/'luau/lua_LICENSE.txt',target/'luau/lua_LICENSE.txt')]:
    destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination)
for name in ['argparse','json','toml','ryml']:
    destination=target/'engine'/name/'LICENSE';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(engine/'extern'/name/'LICENSE',destination)
# The glob implementation is CPOL, not MIT. Preserve its attribution, license
# URI and disclaimer in native distributions. Source is unchanged upstream.
glob=target/'engine/glob';glob.mkdir(parents=True,exist_ok=True)
(glob/'NOTICE.txt').write_text('''Robert A. van Engelen, engelen@genivia.com
match.cpp, August 5, 2019. Distributed under The Code Project Open License.
https://www.codeproject.com/info/cpol10.aspx
https://spdx.org/licenses/CPOL-1.02.html

THIS WORK IS PROVIDED "AS IS", "WHERE IS" AND "AS AVAILABLE", WITHOUT ANY
EXPRESS OR IMPLIED WARRANTIES OR CONDITIONS OR GUARANTEES. YOU, THE USER,
ASSUME ALL RISK IN ITS USE, INCLUDING COPYRIGHT INFRINGEMENT, PATENT
INFRINGEMENT, SUITABILITY, ETC.
''',encoding='utf8',newline='\n')
license=glob/'LICENSE.txt'
if not license.exists():
    with urllib.request.urlopen('https://raw.githubusercontent.com/spdx/license-list-data/main/text/CPOL-1.02.txt',timeout=30) as response:
        text=response.read(65536).decode('utf8')
    if 'The Code Project Open License' not in text:raise RuntimeError('Unexpected license response')
    license.write_text(text,encoding='utf8',newline='\n')
print('Native engine license notices collected')
