"""从章节生成索引，计算互不重复的正文章节字数。仅使用 Python 3 标准库。"""
import re
from pathlib import Path
from collections import Counter
from routes import index_md

ROOT = Path(__file__).resolve().parents[1]
TITLE = '后时代人类睡眠启示录'
VOLUMES = {
    '01': '把明天留到明天',
    '02': '一具身体里的几座钟',
    '03': '谁替城市守夜',
    '04': '清醒着的人如何求助',
    '05': '卧室里的人工智能',
    '06': '睡着以后，我还是谁',
    '07': '餐桌、浴室与卧室',
    '08': '同一间屋里的两种清晨',
    '09': '在一生里学会睡觉',
    '10': '不肯安静的身体',
    '11': '在别处过夜',
    '12': '别的生命怎样睡',
    '13': '带着疑问走进睡眠中心',
    '14': '汉语中的夜晚',
    '15': '梦醒以后留下什么',
    '16': '明天开门的公司',
    '17': '一座城的二十四小时',
    '18': '睡眠研究的证据',
    '19': '疲惫和困倦之间',
    '20': '可以休息的建筑',
    '21': '时间的地理学',
    '22': '夜里不必交卷',
    '23': '一百年前的床头',
    '24': '白天的大脑',
    '25': '安静也能是公共服务',
    '26': '夜晚的故事怎样流传',
    '27': '身体的其他时间表',
    '28': '生病以后，天怎样亮',
    '29': '没有夜晚的工厂',
    '30': '幕后的时钟',
    '31': '说晚安的练习',
    '32': '孤独的人怎样入夜',
    '33': '谁测量了夜晚',
    '34': '不再被数字催眠',
    '35': '一周里不同的星期天',
    '36': '睡眠之外的歇息',
    '37': '明日的卧室',
    '38': '写给二十年后的信',
    '39': '醒来之前',
}
NOTES = '## 注释与延伸阅读'
HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')
def read():
    chapters = {}
    paras = Counter()
    for path in sorted(ROOT.glob('manuscript/*/*.md')):
        vol, num = path.parent.name, path.stem
        source = path.read_text(encoding='utf-8')
        assert vol in VOLUMES and num.isdigit() and len(num)==2, path
        assert source.startswith('# ') and source.count(NOTES)==1, path
        body, refs = source.split(NOTES)
        title = source.splitlines()[0][2:].strip()
        assert title not in [c[0] for c in chapters.values()], title
        prose = re.sub(r'(?m)^#.*$', '', body)
        prose = re.sub(r'\]\([^)]*\)',']',prose)
        n = len(HAN.findall(prose))
        assert n>0 and 'https://' in refs, path
        refs_used = set(re.findall(r'\[(\d+)\]',body))
        refs_listed = set(re.findall(r'(?m)^\[(\d+)\]',refs))
        if refs_used-refs_listed:
            raise ValueError((path,refs_used-refs_listed))
        for para in prose.split('\n\n'):
            cleaned = ''.join(HAN.findall(para))
            if len(cleaned)>=60:
                paras[cleaned]+=1
        chapters[vol,num]=(title,n,path.relative_to(ROOT).as_posix(),source)
    dup=[t[:30] for t,n in paras.items() if n>1]
    assert not dup, ('发现重复段落',dup)
    return chapters

def catalog():
    c = read()
    total = sum(row[1] for row in c.values())
    volumes = len({v for v,n in c})
    status = f'连载初稿 · {volumes} 卷已有正文 · {len(c)} 章 · 正文 {total:,} 汉字 · 目标 1,000,000 汉字（{total/10000:.2f}%）'
    print(status)
    s = ['# '+TITLE, '', '> 一项有益的工作，在夜里十一点五十分完成了。谁说它也必须在这一分钟抵达？', '',
        status,'','[从第一章读起](manuscript/01/01.md)　·　[按问题选章](GUIDE.md)　·　[半夜醒了，先读这一页](manuscript/04/01.md)']
    if (ROOT/'book.epub').exists():
        s[-1]+='　·　[下载离线电子书](https://github.com/Auromix/hou-shidai-renlei-shuimian-qishilu/raw/refs/heads/main/book.epub)'
    s += ['','机器能在人睡着后继续工作，也能在一分钟内叫醒整座楼。怎样让工作继续，又让人安心离开？本书从一封家书、一具身体和一座城市的夜晚出发，寻找各自可行的办法。','','## 按你此刻的处境读','','| 此刻的疑问 | 建议起点 |','| --- | --- |']
    for question,key in [('白天累得厉害，到了晚上怎么反而清醒了？','0201'),('夜里醒一回就说明睡坏了吗？','0301'),('家里有人需要照护，怎样轮到我安心睡？','0303'),('AI 帮我省下了时间，为什么下班更晚？','0102'),('怎样记睡眠日记才有用？','0402'),('我已经戒掉咖啡，还能做什么？','0403'),('该不该相信手表给出的低分？','0501'),('想听 AI 说几句，怎样把深夜的对话收住？','0502'),('我睡着后，以我的名义说出的话算谁的？','0601'),('下午那杯茶会影响晚上吗？','0702'),('两个人一定要共用一张床吗？','0802'),('青春期的孩子为什么不肯关灯？','0901'),('夜里总起床去洗手间，怎么说清楚？','1002'),('旅行时，为什么第一晚特别难睡？','1101'),('别的动物怎么一边睡一边放哨？','1202')]:
        if (key[:2],key[2:]) in c:
            title,_,path,_=c[key[:2],key[2:]]
            s.append(f'| {question} | [{title}]({path}) |')
    for v,vol in VOLUMES.items():
        rows = [(n,*row[:3]) for (a,n),row in c.items() if a==v]
        if not rows: continue
        s+=['',f'## 卷 {v}　{vol}', '']
        for n,title,count,path in rows:
            s.append(f'- {n}　[{title}]({path})')
    s+=['','## 关于这份书稿','','本书面向成年读者，使用 AI 辅助研究和撰写。叙事中的人物、对话和场景除明确标注史料或研究者外均为虚构，不能当作访谈、病历或疗效证据。各章独立编号的注释通向原始研究、指南、著作及其适用范围。','',
        '此版尚未经独立临床审校。健康内容用于科普和准备就诊，不能代替诊疗。困倦时请勿驾驶或操作危险设备。若有人失去反应、出现严重呼吸困难等紧急情况，请立即联系当地急救服务。','',
        '只统计 manuscript 目录中各章正文的汉字，排除标题、注释、书目、标点、数字与拉丁字母。目录、读书札记、电子书副本和未写章节均不计入。运行 `python3 tools/catalog.py` 可复算。运行 `python3 tools/epub.py` 可重建离线电子书，再运行 `python3 tools/check.py` 检查章节、链接与目录是否一致。']
    if (ROOT/'READING.md').exists():
        s += ['','[带着问题选书](READING.md)']
    (ROOT/'GUIDE.md').write_text(index_md(c),encoding="utf-8")
    (ROOT/'README.md').write_text('\n'.join(s)+'\n',encoding='utf-8')
if __name__ == '__main__': catalog()
