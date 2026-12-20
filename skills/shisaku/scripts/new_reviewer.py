"""Scaffold only, never modify an existing perspective."""
import argparse
from pathlib import Path
from catalog import SLUG, dump, require

def scaffold(key, path):
    require(SLUG.fullmatch(key),'Invalid ID')
    base=Path(path)
    base.mkdir()
    for part in ('profile','methodology','challenges'):
        (base/(part+'.md')).write_text(f'# {key} · {part}\n\nTODO EN / JA\n',encoding='utf-8')
    files={
       'sources':[dict(id='passage',kind='A',work='',edition='',locator='',url='',note='')],
       'concepts':[dict(term='',aliases=[],source='passage',meaning='',related=[])],
       'rubric':[dict(criterion='',max=20,source='passage',test='')],
       'evals':[dict(id='e01',type='boundary',prompt='',expected='',source='passage')]}
    for stem,data in files.items():
        (base/(stem+'.json')).write_text(dump(data)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('id')
    p.add_argument('directory')
    a=p.parse_args()
    scaffold(a.id,a.directory)
