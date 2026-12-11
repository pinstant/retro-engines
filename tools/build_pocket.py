"""Rebuild Pocket Match with the retained MIT TLCS-900/H tools, entirely offline."""
from pathlib import Path
import shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
game=ROOT/'games/ngpc-pocket-match' if (ROOT/'games/ngpc-pocket-match').is_dir() else ROOT
tool=ROOT/'vendor/ngpcraft/ngpcraft.py' if (ROOT/'vendor/ngpcraft/ngpcraft.py').is_file() else ROOT/'source/ngpcraft/ngpcraft.py'
subprocess.run([sys.executable,str(tool),'build',str(game)],check=True,cwd=ROOT)
dest=game/'content/game.ngc';dest.parent.mkdir(exist_ok=True)
if '--check' in sys.argv and dest.is_file():
    assert dest.read_bytes()==(game/'bin/main.ngc').read_bytes(),'Pocket Match ROM differs from the committed release content'
shutil.copyfile(game/'bin/main.ngc',dest)
print('Pocket Match original ROM rebuilt:',dest)
