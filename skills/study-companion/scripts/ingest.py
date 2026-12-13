"""Local extraction with content addressing and resumable, per-page checkpoints."""
import argparse, hashlib, io, sys
from pathlib import Path
from study import HOME, TOOLS, atomic, dump, load
from functools import lru_cache
@lru_cache
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()
def ocr(img):
    from PIL import Image
    import numpy as np
    if isinstance(img,bytes): img=Image.open(io.BytesIO(img))
    a=img.convert('RGB')
    a.thumbnail((2400,2400))
    r,_=engine()(np.asarray(a)[:,:,::-1].copy())
    return [{'文字':v[1],'置信':round(float(v[2]),3),'框':np.asarray(v[0]).astype(int).tolist()} for v in r or []]
def measure(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def slides(p,out,mode):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE as ST
    def shapes(seq):
        for a in seq:
            if a.shape_type==ST.GROUP:yield from shapes(a.shapes)
            else: yield a
    for n,slide in enumerate(Presentation(str(p)).slides,1):
        if (out/f'{n:05}.json').exists():continue
        row={'页':n,'正文':[],'表格':[],'插图':[],'强调':[],'检查':[]}
        for j,s in enumerate(shapes(slide.shapes)):
            if s.has_text_frame:
                row['正文'].append(s.text)
                for para in s.text_frame.paragraphs:
                    for run in para.runs:
                        f=run.font
                        rgb=str(f.color.rgb) if str(f.color.type).startswith('RGB') else None
                        if f.bold or rgb:row['强调'].append([run.text,bool(f.bold),rgb])
            if s.has_table:row['表格'].append([[c.text for c in a.cells] for a in s.table.rows])
            if s.shape_type==ST.PICTURE:
                name=f'p{n}-{j}.'+s.image.ext
                (out/name).write_bytes(s.image.blob)
                row['插图'].append(name)
                if mode=='all':
                    try:row[name]=ocr(s.image.blob)
                    except Exception as e:row['检查'].append(str(e))
            if s.has_chart or not (s.has_table or s.has_text_frame or s.shape_type==ST.PICTURE):row['检查'].append(s.name)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:row['备注']=slide.notes_slide.notes_text_frame.text
        if 'oMath' in slide._element.xml or 'graphicData' in slide._element.xml:row['检查'].append('查原页公式、图形与表格')
        atomic(out/f'{n:05}.json',row)
def pdf(p,out,mode):
    import pymupdf
    with pymupdf.open(p) as doc:
        if doc.needs_pass:raise ValueError('PDF 已加密')
        for n,page in enumerate(doc,1):
            if (out/f'{n:05}.json').exists():continue
            t=page.get_text(sort=True)
            row={'页':n,'正文':t,'插图':[]}
            for j,img in enumerate(page.get_images(full=True)):
                b=doc.extract_image(img[0])
                if b and min(b['width'],b['height'])>=64:
                    name=f'p{n}-{j}.'+b['ext'];(out/name).write_bytes(b['image']);row['插图'].append(name)
            if mode=='all' or (mode=='auto' and len(t.strip())<30):
                pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
                pix.save(str(out/f'page-{n}.png'));row['OCR']=ocr(pix.tobytes('png'))
            atomic(out/f'{n:05}.json',row)
def terminology(text,domain='general'):
    if domain!='materials':return []
    pairs={'经体结构':'晶体结构','金体结构':'晶体结构','晶粒度数':'晶粒度','退伙':'退火','回伙':'回火','脆火':'淬火','马氏题':'马氏体','奥氏题':'奥氏体','布拉格脚':'布拉格角'}
    return [{'原文':k,'候选':v,'处理':'请在该时间段回听'} for k,v in pairs.items() if k in text]
def media(p,out,model,language,domain,prompt):
    from faster_whisper import WhisperModel
    m=WhisperModel(str(model),device='cpu',compute_type='int8',local_files_only=True)
    checkpoints=sorted(out.glob('[0-9]*.json'))
    start=float(load(checkpoints[-1])['结束秒']) if checkpoints else 0
    if not prompt and domain=='materials' and language=='zh':
        prompt='材料科学与工程，晶粒，相图，淬火，退火，马氏体，奥氏体，衍射。'
    segs,_=m.transcribe(str(p),language=None if language=='auto' else language,beam_size=3,clip_timestamps=str(start),initial_prompt=prompt or None)
    for n,s in enumerate(segs,len(checkpoints)+1):
        atomic(out/f'{n:05}.json',{'开始秒':s.start,'结束秒':s.end,'听写待核':s.text,'术语疑点':terminology(s.text,domain)})
def extract(p,mode,model,language='auto',domain='general',prompt=''):
    p=p.resolve(); ext=p.suffix.lower()
    digest=measure(p)
    spec=dump(['v3',ext,mode,str(model),language,domain,prompt]) if ext in MEDIA else 'v1'+ext+mode
    out=HOME/'07_系统改进记录'/'解析缓存'/digest/(hashlib.sha256(spec.encode()).hexdigest()[:12])
    out.mkdir(parents=True,exist_ok=True)
    index=out/'index.json'
    if index.exists():
        r=load(index)
        if str(p) not in r['来源']:r['来源'].append(str(p));atomic(index,r)
        return {'复用':str(out),'来源':str(p),'段数':r['段数']}
    if ext=='.pptx':slides(p,out,mode)
    elif ext=='.pdf':pdf(p,out,mode)
    elif ext in {'.jpg','.jpeg','.png','.bmp','.tif','.webp'}:atomic(out/'00001.json',{'OCR':ocr(p.read_bytes())})
    elif ext=='.docx':
        from docx import Document
        doc=Document(p)
        atomic(out/'00001.json',{'正文':[q.text for q in doc.paragraphs],'表格':[[[c.text for c in r.cells] for r in t.rows] for t in doc.tables],'检查':'公式、图片、批注与版面查原件'})
    elif ext in {'.md','.txt','.srt','.vtt'}:atomic(out/'00001.json',{'正文':p.read_text('utf-8-sig')})
    elif ext in MEDIA: media(p,out,model,language,domain,prompt)
    else: raise ValueError('未支持的格式，请先将旧版 .ppt 另存为 .pptx 或 PDF')
    files=sorted(out.glob('[0-9]*.json'))
    if not files: raise ValueError('未提取到有效页或片段')
    r={'来源':[str(p)],'SHA256':digest,'段数':len(files),'缓存':str(out),'需复核':'图片、公式、教师强调及语音术语均需回看原件'}
    atomic(index,r)
    return r
MEDIA={'.wav','.mp3','.mp4','.m4a','.mkv','.mov','.webm','.flac','.aac','.ogg'}
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('files',nargs='+',type=Path)
    a.add_argument('--ocr',choices=['off','auto','all'],default='auto')
    a.add_argument('--model',type=Path,default=TOOLS/'whisper-tiny')
    a.add_argument('--language',default='auto',help='auto 或语种代码，例如 zh、en')
    a.add_argument('--domain',choices=['general','materials'],default='general')
    a.add_argument('--prompt',default='',help='该课程的转写术语提示')
    x=a.parse_args();failed=False
    for p in x.files:
        try:print(dump(extract(p,x.ocr,x.model,x.language,x.domain,x.prompt)))
        except Exception as e:
            failed=True;print(dump({'未完成':str(p),'原因':str(e)}))
    sys.exit(int(failed))
