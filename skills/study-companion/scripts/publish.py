"""Build a native DOCX and a modern XMind workbook with a matching print map."""
from pathlib import Path
import sys, os, json, zipfile, uuid, re, argparse, io, math
from study import dump,load
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as Cell
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
BLUE='173B62';BLACK='203249';GRAY='566B80'
COLOR={'拓展':'694297','论据':BLUE,'例句':'08715F','评价':BLUE,'重点':'AB283D','易错':'AA4C09','技巧':'08715F','考研':'694297','来源':GRAY,'自测':BLUE,'答案':'08715F'}
def el(name,**attrs):
    e=E(name)
    for k,v in attrs.items():e.set(qn('w:'+k),str(v))
    return e
def run(p,text,c=BLACK,b=False,size=11):
    r=p.add_run(text);r.bold=b;r.font.name='Microsoft YaHei';r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(c)
    r._element.rPr.rFonts.set(qn('w:eastAsia'),'微软雅黑')
    return r
def para(p,before=0,after=4,spacing=1.2):
    f=p.paragraph_format;f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=spacing;f.widow_control=True
    p._p.get_or_add_pPr().append(el('w:snapToGrid',val=0))
    return p
def rich(p,text,size=11,c=BLACK,b=False):
    for j,t in enumerate(text.split('**')):
        if t:run(p,t,'AB283D' if j%2 else c,b or j%2==1,size)
def equation(p,tokens):
    def mathpart(parent,parts):
        for t in parts:
            if isinstance(t,str):
                if t=='':continue
                more=re.split(r'(sin|cos|tan|nm)',t)
                if len(more)>1 and t not in ['sin','cos','tan','nm']:
                    mathpart(parent,more)
                    continue
                r=E('m:r')
                if t in ['sin','cos','tan','nm']:
                    pr=E('m:rPr');pr.append(E('m:nor'));r.append(pr)
                w=E('m:t');w.set('{http://www.w3.org/XML/1998/namespace}space','preserve');w.text=t;r.append(w);parent.append(r)
            else:
                kind=next(iter(t));tag,types={'frac':('f',['num','den']),'sub':('sSub',['e','sub']),'sup':('sSup',['e','sup'])}[kind]
                it=E('m:'+tag)
                for name,vals in zip(types,t[kind],strict=True):
                    sub=E('m:'+name);mathpart(sub,vals if isinstance(vals,list) else [vals]);it.append(sub)
                parent.append(it)
    eq=E('m:oMath');mathpart(eq,tokens);p._p.append(eq);p.alignment=Align.CENTER
def link(p,text,url):
    if not re.match('^https?://',url):raise ValueError(url)
    l=E('w:hyperlink');l.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=run(p,text,'255C85',False,9);r.underline=True;l.append(r._r);p._p.append(l)
def table(doc,rows,ratios):
    tbl=doc.add_table(rows=len(rows),cols=len(ratios));tbl.autofit=False
    widths=[Cm(17*x/sum(ratios)) for x in ratios]
    m=E('w:tblCellMar')
    for tag,w in [('top',82),('bottom',82),('left',118),('right',118)]:m.append(el('w:'+tag,w=w,type='dxa'))
    tbl._tbl.tblPr.append(m)
    for c,w in zip(tbl.columns,widths):c.width=w
    for j,row in enumerate(rows):
        r=tbl.rows[j];pr=r._tr.get_or_add_trPr();pr.append(E('w:cantSplit'))
        if not j:pr.append(E('w:tblHeader'))
        for i,(cell,t) in enumerate(zip(r.cells,row,strict=True)):
            cell.width=widths[i];cell.vertical_alignment=Cell.CENTER
            cell._tc.get_or_add_tcPr().append(el('w:shd',fill=BLUE if not j else ('EFF4F8' if j%2 else 'F8FAFC')))
            p=para(cell.paragraphs[0],0,0,1.12);p.paragraph_format.keep_with_next=not j
            rich(p,t,10,'FFFFFF' if not j else BLACK,not j or not i)
def word(s,out,base):
    en=s.get('language','zh').lower().startswith('en')
    names={'重点':'Key idea','易错':'Pitfall','技巧':'Tip','考研':'Exam prep','自测':'Try it','答案':'Answer',
           '来源':'Source','例句':'Example','评价':'Feedback','论据':'Evidence','拓展':'Explore'}
    doc=Document();sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(2);sec.top_margin=Cm(2.05);sec.bottom_margin=Cm(1.85)
    sec.header_distance=sec.footer_distance=Cm(1)
    doc.core_properties.title=s['title'];doc.core_properties.author='Study Companion'
    for style in ['Title','Heading 1','Heading 2']:
        for line in doc.styles[style].element.xpath('./w:pPr/w:pBdr'):line.getparent().remove(line)
    run(para(sec.header.paragraphs[0]),s['course']+'     /     '+s.get('label','Study notes' if en else '复习提要'),BLUE,True,9)
    ft=para(sec.footer.paragraphs[0]);run(ft,s['title'],GRAY,False,9)
    ft.add_run()._r.append(el('w:ptab',alignment='right',relativeTo='margin',leader='none'))
    ft._p.append(el('w:fldSimple',instr='PAGE'))
    for i,b in enumerate(s['blocks']):
        k=b[0];text=b[1]
        if k=='table':table(doc,text,b[2]);continue
        if k in ['title','page','h','sub']:
            sty={'title':'Title','page':'Title','h':'Heading 1','sub':'Heading 2'}[k]
            p=para(doc.add_paragraph(style=sty),0 if k in ['title','page'] else 10,6,1.12)
            if k=='page':p.paragraph_format.page_break_before=True
            p.paragraph_format.keep_with_next=True
            run(p,text,BLUE,True,23 if sty=='Title' else (14 if k=='h' else 12));continue
        p=para(doc.add_paragraph(),3,5)
        if k=='eq':equation(p,text)
        elif k=='image':
            p.alignment=Align.CENTER;p.add_run().add_picture(str((base/text).resolve()),width=Cm(b[2] if len(b)>2 else 16.8))
            if len(b)>3:p._p.xpath('.//wp:docPr')[0].set('descr',b[3])
        elif k=='links':
            run(p,'Sources   ' if en else '资料依据   ',GRAY,True,9)
            for j,(name,url) in enumerate(text):
                if j:run(p,'     ',GRAY,False,9)
                link(p,name,url)
        elif k=='meta':run(p,text,GRAY,False,9.5)
        elif k=='code':
            r=run(p,text,BLACK,False,10)
            r.font.name='Consolas'
            p.paragraph_format.left_indent=Cm(.5)
        elif k=='p':rich(p,text)
        elif k in COLOR:
            run(p,(names[k] if en else k)+'   ',COLOR[k],True,10.5);rich(p,text,10.5,GRAY if k=='来源' else BLACK)
        else:raise ValueError('Unknown block '+k)
    doc.save(out)
    with zipfile.ZipFile(out) as z:
        assert not z.testzip()
        xml=z.read('word/document.xml').decode()
        assert xml.count('<m:oMath>')==sum(b[0]=='eq' for b in s['blocks'])
        assert xml.count('<w:tbl>')==sum(b[0]=='table' for b in s['blocks'])
def uid():return uuid.uuid4().hex[:26]
def node(d):
    if isinstance(d,str):d=[d,[]]
    a={'id':uid(),'class':'topic','title':d[0]}
    if d[1]:a['children']={'attached':[node(v) for v in d[1]]}
    return a
def font(n,bold=False):
    choices=[os.environ.get('STUDY_FONT'),r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc','/System/Library/Fonts/PingFang.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']
    for f in choices:
        if f and Path(f).is_file():return ImageFont.truetype(str(f),n)
    raise ValueError('请设置 STUDY_FONT 指向中文字体')
def render(root,target,course):
    fonts=[font(46,True),font(38,True),font(35)]
    colors=['#1E537E','#007463','#A54910','#674395','#A32942','#215E71']
    def children(n):return n.get('children',{}).get('attached',[])
    widths=[]
    def calc(n,d):
        if len(widths)<=d:widths.append(0)
        f=fonts[min(d,2)];lines=['']
        for c in n['title']:
            if c=='\n' or f.getlength(lines[-1]+c)>(390 if d<2 else 990):lines.append('')
            if c!='\n':lines[-1]+=c
        n['lines']=lines;n['bh']=len(lines)*56+26
        widths[d]=max(widths[d],math.ceil(max(f.getlength(x) for x in lines))+54)
        cs=children(n);n['height']=max(n['bh'],sum(calc(a,d+1) for a in cs)+max(0,len(cs)-1)*(37 if d==0 else 10))
        return n['height']
    ht=calc(root,0);w=sum(widths)+112*(len(widths)-1)+168;h=ht+232
    if w*h>45000000:raise ValueError('请按专题拆分思维导图')
    img=Image.new('RGB',(w,h),'white');g=ImageDraw.Draw(img)
    g.text((80,45),course+'    /    '+root['title'],font=font(40,True),fill='#173B62')
    g.line((82,123,w-82,123),fill='#CAD8E3',width=3)
    def paint(n,d,x,y,col):
        cy=y+n['height']//2;bw=widths[d];bh=n['bh'];cs=children(n)
        if d<=1:g.rounded_rectangle((x,cy-bh//2,x+bw,cy+bh//2),radius=18,fill=col)
        else:g.line((x,cy+bh//2-3,x+bw,cy+bh//2-3),fill=col,width=3)
        for i,t in enumerate(n['lines']):
            g.text((x+(bw//2 if d<2 else 15),cy+(i-(len(n['lines'])-1)/2)*56-3),t,font=fonts[min(d,2)],fill='white' if d<=1 else '#203249',anchor='mm' if d<2 else 'lm')
        for j,c in enumerate(cs):
            cc=colors[j%len(colors)] if d==0 else col
            endy=y+c['height']//2;start=x+bw
            pts=[]
            for t in range(81):
                v=t/80
                pts.append((start+112*v,cy+(endy-cy)*(3*v*v-2*v*v*v)))
            g.line(pts,fill=cc,width=4)
            paint(c,d+1,start+112,y,cc);y+=c['height']+(37 if d==0 else 10)
    paint(root,0,84,156,'#173B62')
    if w<2400:img=img.resize((2400,round(h*2400/w)),Image.Resampling.LANCZOS)
    img.save(target,dpi=(220,220));img.thumbnail((500,500));f=io.BytesIO();img.save(f,format='PNG');return f.getvalue()
def publish(s,folder,base):
    folder.mkdir(exist_ok=True,parents=True)
    pre=s['title']
    if re.search(r'[\\/:*?"<>|]',pre) or not pre.strip():raise ValueError('标题不得含文件路径符号')
    n=1
    while any(p.name.startswith(pre+'-') for p in folder.iterdir()):n+=1;pre=s['title']+f'_v{n}'
    def dest(t):return folder/(pre+'-'+t)
    en=s.get('language','zh').lower().startswith('en')
    if s.get('maps'):
        sheets=[]
        for j,tree in enumerate(s['maps']):
            root=node(tree);root['structureClass']='org.xmind.ui.logic.right'
            sheets.append({'id':uid(),'class':'sheet','title':tree[0],'rootTopic':root})
            th=render(node(tree),dest(('map' if en else '导图')+(str(j+1) if j else '')+'.png'),s['course'])
            if j==0:thumb=th
        with zipfile.ZipFile(dest('map.xmind' if en else '导图.xmind'),'x',zipfile.ZIP_DEFLATED) as z:
            z.writestr('content.json',dump(sheets));z.writestr('metadata.json',dump({'creator':{'name':'Study Companion','version':'2.0.0'},'activeSheetId':sheets[0]['id']}))
            z.writestr('Thumbnails/thumbnail.png',thumb)
            z.writestr('manifest.json',dump({'file-entries':{f:{} for f in z.namelist()}}))
    if s.get('blocks'):word(s,dest('notes.docx' if en else '讲义.docx'),base)
    return [str(p) for p in folder.iterdir() if p.name.startswith(pre+'-')]
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('plan',type=Path);a.add_argument('out',type=Path);x=a.parse_args()
    print(dump(publish(load(x.plan),x.out,x.plan.resolve().parent)))
