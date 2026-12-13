"""Render a trusted generated DOCX through a private Word instance. Never change the source."""
from pathlib import Path
import argparse, json
import win32com.client
import pymupdf
def check(src,folder,dpi):
    folder.mkdir(parents=True,exist_ok=True)
    dest=(folder/(src.stem+'.pdf')).resolve()
    if dest.exists():raise FileExistsError('请改用空的校样目录')
    app=win32com.client.DispatchEx('Word.Application')
    try:
        app.Visible=False;app.DisplayAlerts=0;app.AutomationSecurity=3
        doc=app.Documents.Open(str(src.resolve()),ReadOnly=True,AddToRecentFiles=False,Visible=False)
        try:
            doc.Repaginate()
            print('Word equations',doc.OMaths.Count,'tables',doc.Tables.Count,'images',doc.InlineShapes.Count)
            doc.ExportAsFixedFormat(str(dest),17)
        finally:doc.Close(False)
    finally:app.Quit(False)
    with pymupdf.open(dest) as pdf:
        for n,p in enumerate(pdf,1):
            p.get_pixmap(dpi=dpi,alpha=False).save(str(folder/f'page-{n}.png'))
            print(n,'characters',len(p.get_text()),'outside',sum(not p.rect.contains(pymupdf.Rect(*v[:4])) for v in p.get_text('blocks')))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('docx',type=Path);a.add_argument('folder',type=Path);a.add_argument('--dpi',type=int,default=110);x=a.parse_args()
    check(x.docx,x.folder,x.dpi)
