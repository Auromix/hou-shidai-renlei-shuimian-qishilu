"""Build the parallel edition and count only the original Chinese narrative. Python 3.9+."""
from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape as E
from collections import Counter
import datetime,io,zipfile,re,posixpath,sys
ROOT=Path(__file__).resolve().parents[1]
TITLE='后时代人类睡眠启示录'
EN='Revelations from the Aftertime'
SUB='The Book of Human Sleep'
REPO='https://github.com/Auromix/sleep-in-the-aftertime'
VOLUME=[
('睡过头的葬礼','The Funeral She Slept Through'),('黑石渡','Blackstone Ferry'),('鱼腹上的月亮','The Moon on a Fish’s Belly'),('夜航人的先钱','An Advance for the Night Boat'),
('百井港','Hundred Wells Harbor'),('吃盐的戏班','The Salt-Eating Troupe'),('替人睡觉的行当','Sleep for Hire'),('满城借火','A City in Search of a Flame'),
('长喉','The Long Throat'),('两个父亲的冬天','A Winter of Two Fathers'),('退潮的博物馆','The Museum at Low Tide'),('不曾出生的春天','The Spring That Never Was'),
('七日之前的通缉犯','Wanted Seven Days Ago'),('桑园沉没','The Mulberry Grounds Go Under'),('醒字少一横','A Stroke Missing from Wake'),('有些明天来得很迟','Some Tomorrows Come Late')]
HAN=re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')
WORD=re.compile(r"[A-Za-z]+(?:[’'-][A-Za-z]+)*")
def source(path):
    raw=path.read_text('utf-8')
    lines=[s.strip() for s in raw.splitlines() if s.strip() and '<!-- nav -->' not in s]
    assert lines[0].startswith('# ') and len(lines)>1,path
    assert not any(s.startswith('#') for s in lines[1:]),path
    return lines[0][2:].strip(),lines[1:]
def data():
    rows=[]
    duplicates=Counter()
    for path in sorted((ROOT/'zh').glob('??/??.md')):
        v,n=path.parent.name,path.stem
        title,zh=source(path)
        p=ROOT/'en'/v/path.name
        et,en=source(p) if p.exists() else ('',[])
        if en:
            assert len(zh)==len(en) and [i for i,s in enumerate(zh) if s=='***']==[i for i,s in enumerate(en) if s=='***'],(path,len(zh),len(en))
        count=len(HAN.findall(''.join(zh)))
        words=len(WORD.findall(' '.join(en)))
        for s in zh:
            key=''.join(HAN.findall(s))
            if len(key)>48:duplicates[key]+=1
        rows.append((v,n,title,zh,et,en,count,words))
    assert not [a[:18] for a,b in duplicates.items() if b>1],[(a[:18],b) for a,b in duplicates.items() if b>1]
    for i,vol in enumerate(sorted({r[0] for r in rows})):
        assert int(vol)==i+1
        seq=[int(r[1]) for r in rows if r[0]==vol]
        assert seq==list(range(1,len(seq)+1)),(vol,seq)
    assert len(list((ROOT/'en').glob('??/??.md')))==sum(bool(r[5]) for r in rows)
    assert all(r[5] for r in rows[:sum(bool(r[5]) for r in rows)]), 'a gap in the translation'
    return rows
def status(rows):
    cn=sum(r[6] for r in rows); eng=sum(r[7] for r in rows); count=sum(bool(r[5]) for r in rows)
    final=(ROOT/'NOTES.md').exists() and cn>=1000000 and count==len(rows) and rows[-1][0]=='16'
    chinese_done=cn>=1000000 and rows[-1][0]=='16' and (ROOT/'NOTES.md').exists()
    return (('中英双语初稿已完成' if final else ('中文初稿已完成 · 英文连载中' if chinese_done else '连载中'))+f'　·　中文 {len(rows)} 章，{cn:,} 个正文汉字　·　英文 {count} 章，{eng:,} 词',final)
def md(rows):
    info,done=status(rows)
    s=['# '+TITLE,'','## '+EN+'　·　'+SUB,'','> 陆遥在父亲的葬礼上睡了七分钟。七年后，那七分钟里长出了一座城。','','> Lu Yao slept for seven minutes at her father’s funeral. Seven years later, a city grew out of those seven minutes.','',
    '一部长篇奇幻小说。会说话的人工智能沉默了四十一年，余津城仍在每晚排印明天。校对员陆遥收到一封亡父的来信，请她睡醒后去渡口接他。','',
    'A fantasy novel. Forty-one years after the last AI voice fell silent, the city of Yujin still sets tomorrow in type each night. A proofreader receives a letter from her dead father. When she wakes, will she come and meet him at the ferry?','',
    info,'','[开始阅读](zh/01/01.md)　·　[Read in English](en/01/01.md)　·　[中英对照电子书 / Parallel EPUB]('+REPO+'/raw/refs/heads/main/book.epub)','']
    if (ROOT/'NOTES.md').exists() and rows[-1][0]=='16':
        s+=['[中文全本 EPUB]('+REPO+'/raw/refs/heads/main/zh.epub)'+('　·　[English EPUB]('+REPO+'/raw/refs/heads/main/en.epub)' if done else ''),'']
        if not done:s+=['中文十六卷已完稿。英文按章刊出，中英对照电子书收录已有英译的连续章节。','',
            'The Chinese manuscript is complete in sixteen volumes. The parallel edition follows the English serial, chapter by chapter.','']
    elif not done:s+=['中文目标为一百万正文汉字。英文随连载逐章刊出，电子书收录已有双语对照的章节。','',
        'The novel is in progress. English chapters appear as they are translated. The parallel edition contains every chapter available in both languages.','']
    if done:
        count=sum(1 for r in rows for line in r[3] if line!='***')
        s += [f'全书十六卷，中英逐段对照，共 {count:,} 组正文。每章页首与页尾均可切换语言。','',
              f'All sixteen volumes are available in both languages. The parallel EPUB pairs {count:,} Chinese paragraphs with their English translations. Switch languages at the top or bottom of any chapter on GitHub.','']
    if (ROOT/'NOTES.md').is_file():s+=['[创作与研究札记 / Notes on the Novel](NOTES.md)　含剧透 · Contains spoilers','']
    if len(rows)>50:
        s+=['<details>','<summary>按卷选读 · Jump to a volume</summary>','',
            '| 卷 · Vol. | 中文 | English | 章 · Ch. |','| --- | --- | --- | ---: |']
        for v in sorted({r[0] for r in rows}):
            group=[r for r in rows if r[0]==v]
            title,english=VOLUME[int(v)-1]
            second=f'[{english}](en/{v}/01.md)' if group[0][5] else english
            s.append(f'| {v} | [{title}](zh/{v}/01.md) | {second} | {len(group)} |')
        s+=['','</details>','']
    for i,r in enumerate(rows):
        v,n,t,zh,et,en,*_=r
        if n=='01':
            z,e=VOLUME[int(v)-1];s+=['## '+v+'　'+z+' · '+e,'']
        s.append(f'- {n}　[{t}](zh/{v}/{n}.md)'+(f'　·　[{et}](en/{v}/{n}.md)' if en else ''))
        if i+1==len(rows) or rows[i+1][0]!=v:s+=['']
    s+=['---','','本书以人工智能辅助创作和翻译。人物、城市和技术均属虚构。仅统计中文小说正文的汉字，排除标题、导航、标点、数字、英译及札记。运行 `python3 tools/build.py` 可核对篇章、统计字数、重建目录和双语版电子书。运行 `python3 tools/editions.py` 可另行生成单语版。','',
        'Written and translated with AI assistance. The characters, places and technologies are fictional. Counts exclude titles, navigation and notes. The Chinese and English texts are counted separately. Run `python3 tools/build.py` for the parallel edition and `python3 tools/editions.py` for single-language editions.','']
    (ROOT/'README.md').write_text('\n'.join(s),'utf-8')
CSS="""@charset "UTF-8";
body{margin:5% 6%;font-family:serif;line-height:1.75;}
h1,h2,h3{font-weight:500;line-height:1.4;page-break-after:avoid;text-align:left}
h1{font-size:1.75em;letter-spacing:.04em;margin:1em 0 .25em;}
h2{font-size:1.26em;margin:0 0 1.85em;}
p{orphans:2;widows:2;margin:0;}
p.en{font-size:.94em;line-height:1.5;margin:.34em 0 1.25em;padding-left:.74em;border-left:.08em solid #a78755;}
p.label{font-size:.87em;letter-spacing:.08em;color:#9a713b;margin-top:2em;}
section.cover{background:#112d33;color:#fcf0d8;padding:14% 9% 16%;text-align:left;}
.cover h1{font-size:2.3em;letter-spacing:.10em;line-height:1.43;margin:1.3em 0 1.3em;}
.cover h2{font-size:1.35em;margin-bottom:.35em;}
.cover p{font-size:.94em;letter-spacing:.04em;color:#edd2a4;}
hr{border:none;border-top:1px solid #b18b54;width:18%;margin:2.4em auto;}
nav ol{list-style:none;padding-left:1em;}nav>ol{padding-left:0}nav li{margin:.7em 0}nav a{color:inherit;text-decoration:none;}
"""
def page(title,s):
    return '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="zh-CN" lang="zh-CN"><head><title>'+E(title)+'</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>'+s+'</body></html>'
def epub(rows):
    paired=[r for r in rows if r[5]]
    files={'title.xhtml':page(TITLE,'<section class="cover" epub:type="titlepage"><p>中英对照　／　FICTION</p><h1>后时代<br/>人类睡眠<br/>启示录</h1><h2 lang="en" xml:lang="en">'+EN+'</h2><p lang="en" xml:lang="en">'+SUB+'</p></section>')}
    toc=['<nav epub:type="toc" id="toc"><h1>目录 · Contents</h1><ol>']
    for v in sorted({r[0] for r in paired}):
        z,e=VOLUME[int(v)-1]
        toc.append(f'<li><a href="ch{v}01.xhtml">{v}　{E(z)} · {E(e)}</a><ol>')
        for a,n,t,zh,et,en,_,_ in paired:
            if a!=v:continue
            path='ch'+v+n+'.xhtml'
            toc.append(f'<li><a href="{path}">{n}　{E(t)} · {E(et)}</a></li>')
            u=[f'<p class="label">{v}　{E(z)}　／　{n}</p><h1>{E(t)}</h1><h2 lang="en" xml:lang="en">{E(et)}</h2><main>']
            for x,y in zip(zh,en):
                if x=='***':u.append('<hr/>')
                else:u.append('<p class="zh">'+E(x)+'</p><p class="en" lang="en" xml:lang="en">'+E(y)+'</p>')
            files[path]=page(t,'\n'.join(u)+'</main>')
        toc.append('</ol></li>')
    files['nav.xhtml']=page('目录 · Contents',''.join(toc)+'</ol></nav>')
    files['end.xhtml']=page('关于本书','<h1>关于本书 · About</h1><p>长篇奇幻小说 · 中英对照 '+str(len(paired))+' 章</p><p>使用人工智能辅助创作与翻译。人物、地名、技术及经历均属虚构。</p><p class="en" lang="en" xml:lang="en">A fantasy novel in Chinese and English. Written and translated with AI assistance. All characters, places, technologies and events are fictional.</p>')
    order=['title.xhtml','nav.xhtml']+[x for x in files if x.startswith('ch')]+['end.xhtml']
    manifest=['<item id="css" href="style.css" media-type="text/css"/>'];spine=[]
    for name in order:
        i=name.split('.')[0]
        extra=' properties="nav"' if i=='nav' else ''
        manifest.append(f'<item id="{i}" href="{name}" media-type="application/xhtml+xml"{extra}/>')
        spine.append(f'<itemref idref="{i}"/>')
    updated=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    package=('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="zh-CN">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="book-id">urn:uuid:a382c978-5c98-48fd-ae5b-ec5270aeb127</dc:identifier><dc:title>'+TITLE+'</dc:title>'
        '<dc:language>zh-CN</dc:language><dc:language>en</dc:language><meta property="dcterms:modified">'+updated+'</meta></metadata><manifest>'+''.join(manifest)+'</manifest><spine>'+''.join(spine)+'</spine></package>')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr('EPUB/package.opf',package)
        z.writestr('EPUB/style.css',CSS)
        for name,content in files.items():z.writestr('EPUB/'+name,content)
    with zipfile.ZipFile(buf) as z:
        assert z.testzip() is None and z.namelist()[0]=='mimetype'
        for f in z.namelist():
            if f.endswith(('.xhtml','.opf','.xml')):
                element=ET.fromstring(z.read(f))
                for node in element.iter():
                    link=node.get('href')
                    if link: assert posixpath.join(posixpath.dirname(f),link) in z.namelist(),link
        for v,n,title,zh,et,en,_,_ in paired:
            xml=ET.fromstring(z.read(f'EPUB/ch{v}{n}.xhtml'))
            for tag,body in [('zh',zh),('en',en)]:
                assert [p.text for p in xml.findall(f'.//{{*}}p[@class="{tag}"]')]==[s for s in body if s!='***'],(v,n,tag)
    (ROOT/'book.epub').write_bytes(buf.getvalue())
if __name__=='__main__':
    rows=data()
    print(status(rows)[0])
    md(rows);epub(rows)
    for p in ROOT.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
            if not link.startswith(('http','#')):assert (p.parent/link).is_file(),(p,link)
    print('Checked chapter sequence, paragraphs in both languages, contents and local links.')
