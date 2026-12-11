"""Stage the four approved, unmodified author ROMs and their source/rights records.

Inputs under ignored build/upstream are downloaded from the author URLs below.
Normal package builds are offline; this preparation step is not used by CI.
"""
from pathlib import Path
import hashlib,json,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/'build/upstream'

def copy(source,dest):
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
def archive_tree(source,out):
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(source.rglob('*')):
            if p.is_file() and not any(s in ['.git','build','bin','__pycache__'] for s in p.relative_to(source).parts):
                z.write(p,p.relative_to(source).as_posix())
def archive_git(source,ref,out):
    subprocess.run(['git','-C',str(source),'archive','--format=zip','--output='+str(out),ref],check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

GAMES=[
 ('gba-2048','gba','2048-advance','2048 Advance','1.3.1','Puzzle','CC0-1.0',
  '2048-advance.gba','Basil Termini','https://basil-termini.itch.io/2048-advance','https://github.com/Paperdomo101/2048-GBA',
  'Join equal numbered tiles to reach 2048. Arrows or the D-pad move tiles; Enter/Start saves the game. F5 saves a state; F8 restores it; Home opens the system menu.'),
 ('sg1000-retropipe','sg1000','retropipe','RetroPIPE','0.2','Puzzle','MIT',
  'retropipe_v0-2-0_sc3000.sg','Troy Schrapel / visrealm','https://github.com/visrealm/retropipe/releases/tag/v0.2','https://github.com/visrealm/retropipe',
  'Connect pipe pieces before the flow catches up in this pipe puzzle by Troy Schrapel. Arrows/D-pad move; Z/X or the face buttons place pieces. Enter pauses. F5 saves; F8 restores; Home opens the system menu.'),
 ('pce-maped','pce','maped-platformer','MAPeD Platformer (Prototype)','0.75-beta','Platformer','MIT',
  'game_prototype_huc.pce','0x8BitDev','https://github.com/0x8BitDev/MAPeD-SPReD/releases/tag/v0.75-beta','https://github.com/0x8BitDev/MAPeD-SPReD',
  'The original playable MAPeD/SPReD game prototype by 0x8BitDev: explore a scrolling platform world, collect diamonds and use ladders. Arrows/D-pad move; Z/X are the two action buttons. Home opens the system menu. Manual states are unavailable; use Pinstant suspend/resume.'),
 ('lynx-grail','lynx','grail-lava-kingdom','Grail of the Lava Kingdom','2019','Adventure','MIT',
  'lava.lnx','Annorah Beeson / Patrick Beeson','https://sourceforge.net/projects/grail-of-the-lava-kingdom/','https://sourceforge.net/projects/grail-of-the-lava-kingdom/files/',
  'A small exploratory Lynx homebrew by Annorah Beeson (concept/art) and Patrick Beeson (programming). Collect keys and seek the grail while avoiding lava. Arrows/D-pad move; Home opens the system menu. Manual states are unavailable; use Pinstant suspend/resume.'),
]
for slug,system,short,title,version,category,licence,rom,author,release,source,description in GAMES:
    folder=ROOT/'games'/slug
    for name in ['content','source','licenses','artwork']: (folder/name).mkdir(parents=True,exist_ok=True)
    ext=Path(rom).suffix;copy(UP/rom,folder/'content'/('game'+ext))
    if system=='gba':
        archive_tree(UP/'2048-gba',folder/'source/upstream-source.zip')
        copy(UP/'2048-gba/LICENSE',folder/'licenses/upstream-CC0.txt')
        for name in ['libtonc.txt','maxmod.txt','gba_crt0.s']:copy(UP/name,folder/'source'/name)
        copy(ROOT/'vendor/mgba/LICENSE',folder/'licenses/startup-MPL-2.0.txt')
        copy(UP/'libtonc.txt',folder/'licenses/libtonc.txt');copy(UP/'maxmod.txt',folder/'licenses/maxmod.txt')
        copy(UP/'2048-cover-original',folder/'artwork/original-cover.png')
        copy(UP/'2048-gba/graphics/titlebg0.png',folder/'artwork/original-title.png')
    elif system=='sg1000':
        archive_git(UP/'retropipe','v0.2',folder/'source/upstream-source.zip')
        copy(UP/'retropipe/LICENSE',folder/'licenses/upstream-MIT.txt')
        copy(UP/'cvbasic/LICENSE.txt',folder/'licenses/CVBasic-BSD-2-Clause.txt')
        copy(UP/'retropipe/res/logo-large.png',folder/'artwork/original-wordmark.png')
    elif system=='pce':
        archive_git(UP/'maped','v0.75-beta',folder/'source/upstream-source.zip')
        copy(UP/'maped/LICENSE.txt',folder/'licenses/upstream-MIT.txt')
        copy(UP/'huc/LICENSE',folder/'source/HuC-LICENSE.txt')
    else:
        archive_tree(UP/'grail-source',folder/'source/upstream-source.zip')
        # The author's project metadata explicitly selects MIT; retain their
        # actual source credits and the licence grant without inventing a name.
        grant=(ROOT/'LICENSE').read_text().split('Permission is hereby',1)[1]
        (folder/'licenses/upstream-MIT.txt').write_text('MIT licence, as selected by the author on SourceForge.\nConcept/art: Annorah Beeson. Programming: Patrick Beeson.\n'+release+'\n\nPermission is hereby'+grant)
        copy(UP/'readme.txt',folder/'source/upstream-readme.txt')
    record=dict(author=author,release_url=release,source_url=source,licence=licence,
                rom_sha256=sha(folder/'content'/('game'+ext)),rom_modified=False,
                source_archive_sha256=sha(folder/'source/upstream-source.zip'))
    if system in ['gba','sg1000','pce']:
        repo,ref={'gba':('2048-gba','HEAD'),'sg1000':('retropipe','v0.2^{commit}'),'pce':('maped','v0.75-beta^{commit}')}[system]
        record['source_commit']=subprocess.check_output(['git','-C',str(UP/repo),'rev-parse',ref],text=True).strip()
    (folder/'PROVENANCE.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    (folder/'CREDITS.txt').write_text(title+'\nOriginal game: '+author+'\n'+release+'\n\nPinstant packaging: mad ninja. Original game ROM unmodified.\nSee licenses/ and PROVENANCE.json. New cover illustrations/title treatments are identified in artwork/*generation.json.\n',encoding='utf-8')
    identity=f'org.pinstant.{system}.{short}'
    media={k:'media/'+k+'.png' for k in ['icon','hero','logo','card','cover']}
    manifest=dict(id=identity,title=title,version=1,version_name=version+'-pinstant',creator=dict(id='madninja',name='mad ninja'),category=category,age_rating=dict(system='PEGI',value=3),description=description,license=licence,links=[dict(type='source',url=source,label='Author source; source snapshot also included')],type='game',requires=dict(format=system,format_api=1),content=['content/game'+ext],tags=['homebrew'],media=media)
    data=[dict(**{'from':n,'to':n}) for n in ['content','source','artwork','PROVENANCE.json','CREDITS.txt']]
    data += [{'from':'../../tools/homebrew_art.py','to':'artwork/homebrew_art.py'}]
    build=dict(data=data,licenses=[p.relative_to(folder).as_posix() for p in sorted((folder/'licenses').glob('*'))]+['../../licenses/ARTWORK.txt'])
    (folder/'pin.json').write_text(json.dumps(dict(sdk_min='1.0.0-rc12',manifest=manifest,build=build),indent=2)+'\n',encoding='utf-8')
    print(identity,'unmodified ROM, source and licences staged')
