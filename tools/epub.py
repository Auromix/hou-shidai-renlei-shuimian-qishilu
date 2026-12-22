"""Build an offline EPUB 3 with chapter-local citations from the book's Markdown subset."""
from pathlib import Path
from html import escape
import re, zipfile, datetime, io, posixpath
from xml.etree import ElementTree as ET
from routes import live
from catalog import ROOT,TITLE,VOLUMES,NOTES,read,catalog

css = """
@charset "UTF-8";
body { margin: 5% 6%; font-family: serif; line-height: 1.82; text-align: justify; }
h1,h2,h3 { line-height: 1.4; text-align: left; page-break-after: avoid; font-weight: 600; }
h1 { margin: 1em 0 1.5em; font-size: 1.68em; }
h2 { margin: 2.1em 0 1em; font-size: 1.22em; }
p { margin: .6em 0; orphans:2; widows:2; }
main p { text-indent: 2em; }
main h2+p,main p:first-child,aside p { text-indent:0; }
blockquote { margin:1.2em .45em 1.2em .8em; padding:0 0 0 1em; border-left: .15em solid #b58750;}
blockquote p { text-indent:0; }
.kicker { font-size:.86em; letter-spacing:.1em; color:#987246; text-indent:0; margin-top:2em; }
.cover { padding: 12% 8% 15%; background-color:#122536; color:#faf2df; text-align:left; }
.cover h1 { font-size:2.12em; margin:1.6em 0 2.5em; letter-spacing:.08em; }
.cover p { font-size:.9em; margin:.5em 0; }
.cover .rule { height:1px; background-color:#d1a675; margin:1.8em 0; width:22%; }
.cover .subtitle {color:#d6b782;}
aside {margin-top:2.4em; font-size:.86em; border-top:1px solid #b58750; overflow-wrap:break-word; }
a {color:inherit; text-decoration:underline;}
a.cite {font-size:.7em; vertical-align:super; text-decoration:none;}
nav ol { padding-left:1.15em; list-style-type:none; }
nav>ol {padding-left:0;}
nav>ol>li {margin:1.1em 0;}
nav a {text-decoration:none;}
nav li {text-align:left; margin:.48em 0;}
hr {margin:2em auto;width:25%;border:0;border-top:1px solid #b58750;}
"""
def page(title,content):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="zh-CN" lang="zh-CN">'
            '<head><title>'+escape(title)+'</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>'+content+'</body></html>')
def inline(s,refs=()):
    s=escape(s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    s=re.sub(r'\[([^\]]+)\]\((https?://[^\s]+?)\)(?=[^a-zA-Z0-9_/.)]|$)',r'<a href="\2">\1</a>',s)
    def cite(m):
        k=m.group(1)
        return '<a class="cite" href="#note'+k+'">['+k+']</a>' if k in refs else m.group(0)
    return re.sub(r'\[(\d+)\]',cite,s)
def chapter(v,n,title,source):
    body,notes=source.split(NOTES)
    refs=set(re.findall(r'(?m)^\[(\d+)\]',notes))
    a=['<p class="kicker">卷 '+v+'　'+VOLUMES[v]+'　／　'+n+'</p>','<h1>'+escape(title)+'</h1><main>']
    for line in body.splitlines()[1:]:
        line=line.strip()
        if not line or line=='>':continue
        if line=='---':a.append('<hr/>')
        elif line.startswith('## '):a.append('<h2>'+inline(line[3:])+'</h2>')
        elif line.startswith('### '):a.append('<h3>'+inline(line[4:])+'</h3>')
        elif line.startswith('> '):a.append('<blockquote><p>'+inline(line[2:],refs)+'</p></blockquote>')
        elif line.startswith('- '):a.append('<p>•　'+inline(line[2:],refs)+'</p>')
        else:a.append('<p>'+inline(line,refs)+'</p>')
    a.append('</main><aside><h2>注释与延伸阅读</h2>')
    for line in notes.splitlines():
        if not line.strip():continue
        m=re.match(r'\[(\d+)\]',line)
        a.append(('<p id="note'+m[1]+'">' if m else '<p>')+inline(line)+'</p>')
    a.append('</aside>')
    return page(title,'\n'.join(a))
def validate(target):
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and z.namelist()[0]=='mimetype'
        for f in z.namelist():
            if f.endswith(('.xhtml','.opf','.xml')):
                root=ET.fromstring(z.read(f))
                ids=[k.get('id') for k in root.iter() if k.get('id')]
                assert len(ids)==len(set(ids)),f
                for a in root.iter():
                    href=a.get('href','')
                    if not href or href.startswith('https://') or href.startswith('http://'):continue
                    if href.startswith('#'):assert href[1:] in ids,(f,href)
                    else:assert posixpath.join(posixpath.dirname(f),href) in z.namelist(),(f,href)
def build():
    chapters=read()
    total=sum(x[1] for x in chapters.values())
    vols=[k for k in VOLUMES if any(v==k for v,n in chapters)]
    status=f'{len(vols)} 卷选章　·　共 {len(chapters)} 章　·　正文 {total:,} 字'
    files={}
    files['title.xhtml']=page(TITLE,'<section class="cover" epub:type="titlepage"><p class="subtitle">睡眠指导书　／　连载初稿</p><div class="rule"></div><h1>后时代<br/>人类睡眠<br/>启示录</h1><p>当机器永远在线，<br/>人如何安心睡去？</p><div class="rule"></div><p>'+status+'</p></section>')
    files['intro.xhtml']=page('给读者','<p class="kicker">翻开这本书以前</p><h1>给读者</h1><p>现在已经很晚了？你可以从<a href="ch0401.xhtml">《半夜两点，先把问题问小一点》</a>开始，也可以直接合上这本书。</p><p>如果你在为家人的呼吸担心，请读<a href="ch0404.xhtml">《鼾声忽然停下的那一刻》</a>。如果深夜的工作消息总是送到枕边，请从<a href="ch0101.xhtml">一封家书</a>开始。</p><p>本书面向成年读者，使用 AI 辅助研究与撰写。人物对话和叙事场景除注明来自史料或研究外均为虚构。各章文末列出研究与读物，打开外部资料需要联网。</p><p>这是尚未经过独立临床审校的部分初稿，目标为一百万正文汉字。书中健康信息供科普与就诊准备使用，不能替代医疗服务。困倦时请勿驾驶或操作危险设备。若有人失去反应、严重呼吸困难，请立即联系当地急救服务。</p>')
    toc=['<nav epub:type="toc" id="toc"><h1>目录</h1><ol><li><a href="intro.xhtml">给读者</a></li>']
    paths=['<h1>从一个问题开始</h1>']
    for heading,items in live(chapters):
        paths.append('<h2>'+escape(heading)+'</h2>')
        for q,key,note,title,path in items:
            paths.append('<p><a href="ch'+key+'.xhtml"><strong>'+escape(q)+'</strong></a><br/>'+escape(note)+'</p>')
    files['guide.xhtml']=page('从一个问题开始',''.join(paths))
    toc.append('<li><a href="guide.xhtml">从一个问题开始</a></li>')
    for vol in vols:
        toc.append(f'<li><a href="ch{vol}01.xhtml"><strong>卷 {vol}　{VOLUMES[vol]}</strong></a><ol>')
        for (v,n),(title,count,path,src) in chapters.items():
            if v!=vol:continue
            name='ch'+v+n+'.xhtml'
            files[name]=chapter(v,n,title,src)
            toc.append(f'<li><a href="{name}">{n}　{escape(title)}</a></li>')
        toc.append('</ol></li>')
    if (ROOT/'READING.md').is_file():
        text=(ROOT/'READING.md').read_text(encoding='utf-8')
        parts=['<h1>带着问题选书</h1>']
        for line in text.splitlines()[1:]:
            if line.startswith('## '):parts.append('<h2>'+inline(line[3:])+'</h2>')
            elif line.strip():parts.append('<p>'+inline(line)+'</p>')
        files['reading.xhtml']=page('带着问题选书','\n'.join(parts))
        toc.append('<li><a href="reading.xhtml"><strong>附录　带着问题选书</strong></a></li>')
    files['nav.xhtml']=page('目录','\n'.join(toc)+'</ol></nav>')
    order=['title.xhtml','intro.xhtml','nav.xhtml','guide.xhtml']+[p for p in files if p.startswith('ch') or p=='reading.xhtml']
    manifest=['<item id="css" href="style.css" media-type="text/css"/>']
    spine=[]
    for name in order:
        i=name.split('.')[0]
        extra=' properties="nav"' if i=='nav' else ''
        manifest.append(f'<item id="{i}" href="{name}" media-type="application/xhtml+xml"{extra}/>')
        spine.append(f'<itemref idref="{i}"/>')
    updated=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    package=('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="zh-CN">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="book-id">urn:uuid:ec18f35a-762b-44e5-9859-286ea5832166</dc:identifier><dc:title>'+TITLE+'</dc:title>'
        '<dc:language>zh-CN</dc:language><meta property="dcterms:modified">'+updated+'</meta></metadata><manifest>'+''.join(manifest)+'</manifest><spine>'+''.join(spine)+'</spine></package>')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr('EPUB/package.opf',package)
        z.writestr('EPUB/style.css',css)
        for name,content in files.items():z.writestr('EPUB/'+name,content)
    validate(buf)
    (ROOT/'book.epub').write_bytes(buf.getvalue())
    catalog()
if __name__=='__main__': build()
