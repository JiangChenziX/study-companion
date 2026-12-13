"""Local, file-based study records. No daemon or remote synchronization."""
import argparse, json, os, re, sys, uuid, zipfile
from collections import defaultdict
from pathlib import Path
from datetime import datetime
if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
HOME=Path(os.environ.get("STUDY_HOME",Path.home()/"Documents"/"StudyCompanion")).expanduser().resolve()
TOOLS=Path(os.environ.get("STUDY_TOOLS",HOME/"tools"))
PROFILE="00_个人学习档案"
AREAS={'偏好':PROFILE+'/反馈','档案':PROFILE+'/学习特点','进度':'01_专业课程/进度','考研':'02_考研专区/考点映射','知识':'03_专业知识库/知识点','命题':'01_专业课程/命题分析','作答':'04_错题与训练/测试记录','错题':'04_错题与训练/错题本','产物':'05_复习资料成品/索引','经验':'07_系统改进记录/复盘','任务':'07_系统改进记录/进度'}
SEEDS={
'个人基本信息':'课程、学习阶段、考试日期和教材版本按实际资料增量记录。',
'学习偏好':'精炼优先，按学科提供讲解、示例与练习。分开考试要求、相关拓展和个人掌握情况。互动测试一次一题。',
'排版审美偏好':'默认可编辑 Word、XMind 和高清 PNG。A4 纵向单栏，局部并排对照，留少量批注空间。深蓝标题、深红关键、橙色易错、墨绿技巧、紫色拓展、灰色来源，黑白打印有文字标签。以课程目标为准，按需调整表格和笔记。其他格式按需生成。'}
def stamp(): return datetime.now().astimezone().isoformat(timespec='microseconds')
def dump(x): return json.dumps(x,ensure_ascii=False,indent=2)
def load(p): return json.loads(Path(p).read_text('utf-8-sig'))
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name('.'+uuid.uuid4().hex+'.part')
    tmp.write_text(data if isinstance(data,str) else dump(data),encoding='utf-8')
    tmp.replace(p)
def key(s):
    if not isinstance(s,str) or re.match(r'(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)',s) or not re.fullmatch(r'[\w.-]{1,88}',s) or s.endswith('.') or s in ('.','..'): raise ValueError('请使用简短的中文、字母、数字、下划线或连字符作 ID')
    return s
def init():
    dirs=[*AREAS.values(),'06_优秀模板','07_系统改进记录/技能版本','07_系统改进记录/解析缓存']
    for prefix,items in [('02_考研专区',['考研大纲','历年真题','复习进度']),('03_专业知识库','基础概念 公式定律 案例与论证 语言与表达 方法与技能 图表与作品 题型解法 易混辨析 跨课程关联'.split()),('05_复习资料成品',['Word讲义','思维导图','其他资料'])]:
        dirs.extend(prefix+'/'+i for i in items)
    for i in dirs: (HOME/i).mkdir(parents=True,exist_ok=True)
    for title,body in SEEDS.items():
        p=HOME/PROFILE/(title+'.md')
        if not p.exists(): atomic(p,'# '+title+'\n\n'+body+'\n')
    return str(HOME)
def path(kind,id): return HOME/AREAS[kind]/(key(id)+'.json')
def history(kind,id): return HOME/'07_系统改进记录'/'历史'/kind/key(id)
def readall(kind=None):
    for k in ([kind] if kind else AREAS):
        for p in sorted((HOME/AREAS[k]).glob('*.json')): yield load(p)
def courses(r):
    value=r.get('课程',[])
    if isinstance(value,str): value=[value]
    if not isinstance(value,list) or any(not isinstance(v,str) or not v.strip() for v in value):
        raise ValueError('课程需为课程名称或非空名称数组')
    return sorted({v.strip() for v in value},key=str.casefold)
def matches(r,course):
    return not course or course.strip().casefold() in {v.casefold() for v in courses(r)}
def save(r):
    k,i=r['类型'],r['id']
    p=path(k,i)
    if not r.get('内容') or not r.get('依据'): raise ValueError('缺少内容或依据')
    if k in ('作答','错题','命题','产物','知识') and not courses(r): raise ValueError('请记录所属课程或跨课范围，以便后续检索')
    if k=='作答':
        if len(courses(r))!=1: raise ValueError('作答需指定一门课程，综合任务可使用独立的综合课程名')
        if not isinstance(r.get('知识点'),str) or not r['知识点'].strip():raise ValueError('请填写知识点或技能名称')
        graded=type(r.get('正确')) is bool
        rubric=r.get('分项反馈')
        if rubric is not None and (not isinstance(rubric,dict) or not rubric or not all(isinstance(v,str) and v.strip() for v in rubric.values())):
            raise ValueError('分项反馈须为维度到具体反馈文字的映射')
        if not graded and (not rubric or r.get('正确') is not None):
            raise ValueError('客观题需布尔值正确，开放题可只填分项反馈')
        if graded or '等级' in r:
            if r.get('等级') not in ['L1','L2','L3','L4','L5'] or type(r.get('提示'))!=bool:
                raise ValueError('客观题或已评级作答需有等级和是否提示')
        if '提示' in r and type(r['提示']) is not bool: raise ValueError('提示应为布尔值')
        if r.get('提示') and r.get('等级') in ('L4','L5'): raise ValueError('依赖提示不能单独证明熟练')
    if k=='知识' and r.get('状态') not in ('已核实','有来源','待核实','冲突','已纠错'): raise ValueError('须声明核实状态')
    prev=load(p) if p.exists() else {}
    if prev and {v.casefold() for v in courses(prev)}!={v.casefold() for v in courses(r)}:
        raise ValueError('同一 ID 属于不同课程，请用新的课程前缀 ID，勿覆盖已有记录')
    if prev and all(prev.get(x)==v for x,v in r.items()) and set(prev)-set(r)<=set(['版本','更新']): return str(p)
    if prev:
        if k=='作答' and '修正原因' not in r: raise ValueError('新作答请用新 ID，修正记录需注明修正原因')
        atomic(history(k,i)/(str(prev['版本'])+'.json'),prev)
    r={**r,'更新':stamp(),'版本':prev.get('版本',0)+1}
    atomic(p,r)
    return str(p)
def stats(query,course=None):
    groups=defaultdict(list)
    for r in readall('作答'):
        if not matches(r,course) or query.casefold() not in dump(r).casefold():continue
        label='、'.join(courses(r)) or '未标课程'
        groups[(label,r['知识点'])].append(r)
    out={}
    for (label,k),g in groups.items():
        g.sort(key=lambda x:x.get('日期') or x['更新'])
        graded=[x for x in g if type(x.get('正确')) is bool]
        feedback=[x['分项反馈'] for x in g if x.get('分项反馈')]
        dst=out if course else out.setdefault(label,{})
        rated=[x for x in g if x.get('等级')]
        dst[k]={'最近证据等级':rated[-1]['等级'] if rated else 'L0 未评估','总数':len(g),'可判对错数':len(graded),
                '正确数':sum(x['正确'] for x in graded),'独立答对':sum(x['正确'] and x.get('提示') is False for x in graded),
                '最近':g[-1].get('日期') or g[-1]['更新'],'错误原因':[x.get('错因','待分析') for x in graded if not x['正确']],
                '最近分项反馈':feedback[-1] if feedback else None}
    return out or '暂无作答证据，L0 未评估'
def backup():
    src=Path(__file__).resolve().parents[1]
    p=HOME/'07_系统改进记录'/'技能版本'/('study-companion-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.zip')
    p.parent.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:
        for rel in ['SKILL.md','agents/openai.yaml','references/local.md','references/subjects.md',
                    'references/exam.md','references/production.md','scripts/study.py',
                    'scripts/check_word.py','scripts/publish.py','scripts/ingest.py','requirements.txt']:
            f=src/rel
            if f.is_file(): z.write(f,f.relative_to(src.parent))
    return str(p)
def main():
    a=argparse.ArgumentParser()
    s=a.add_subparsers(dest='op',required=True)
    for n in ['init','backup']: s.add_parser(n)
    s.add_parser('profile').add_argument('--course')
    for n in ['find','stats','export']:
        t=s.add_parser(n);t.add_argument('query',nargs='?',default='');t.add_argument('--course')
        if n!='stats':t.add_argument('--kind',choices=AREAS)
    s.add_parser('put').add_argument('file')
    for name in ['forget','restore']:
        t=s.add_parser(name);t.add_argument('kind',choices=AREAS);t.add_argument('id')
        if name=='restore': t.add_argument('version',type=int)
    x=a.parse_args()
    if x.op=='init': return init()
    if x.op=='backup': return backup()
    if x.op=='profile': return [p.read_text('utf-8-sig') for p in (HOME/PROFILE).glob('*.md')]+[v for k in ('偏好','档案') for v in readall(k) if not v.get('课程') or matches(v,x.course)]
    if x.op=='stats': return stats(x.query,x.course)
    if x.op in ('find','export'):
        rows=[r for r in readall(x.kind) if matches(r,x.course) and x.query.casefold() in dump(r).casefold()]
        if x.op=='export':return {'档案':[p.read_text('utf-8-sig') for p in (HOME/PROFILE).glob('*.md')],'记录':rows}
        return rows
    if x.op=='put':
        rows=load(x.file)
        return [save(r) for r in (rows if isinstance(rows,list) else [rows])]
    p=path(x.kind,x.id); h=history(x.kind,x.id)
    if x.op=='restore':
        r=load(h/(str(x.version)+'.json'));r['修正原因']='恢复版本 '+str(x.version)
        return save(r)
    if x.op=='forget':
        p.unlink(missing_ok=True)
        for f in h.glob('*.json'):
            if f.stem.isdecimal(): f.unlink()
        return '已删除该条记录及其内部历史，另存文档和独立导出不受影响'
if __name__=='__main__': print(dump(main()))
