"""Create single-language reading editions from the same verified manuscripts."""
import sys,io,zipfile,datetime,html,uuid,os,posixpath
from pathlib import Path
from xml.etree import ElementTree as ET
from build import data,VOLUME,TITLE,EN,SUB,CSS
E=html.escape
def make(rows,lang,out):
    en=lang=='en'
    entries=[(v,n,et if en else t,eng if en else cn) for v,n,t,cn,et,eng,_,_ in rows if not en or eng]
    if not entries:return
    language='en' if en else 'zh-CN'
    name=EN if en else TITLE
    sub=SUB if en else '长篇幻想小说'
    filetitle=EN if en else TITLE+'_中文版'
    def page(title,body):
        return f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{language}" xml:lang="{language}"><head><title>{E(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>{body}</body></html>'
    notice='Fiction written and translated with AI assistance.' if en else '人物、技术及经历均属虚构。使用人工智能辅助创作。'
    items={'title':page(name,f'<section class="cover" epub:type="titlepage"><p>{sub}</p><h1>{name}</h1><p>{notice}</p></section>'),'nav':''}
    toc='Contents' if en else '目录'
    nav=[f'<nav id="toc" epub:type="toc"><h1>{toc}</h1><ol>']
    for v in sorted({v for v,_,_,_ in entries}):
        part=[entry for entry in entries if entry[0]==v]
        heading=VOLUME[int(v)-1][int(en)]
        nav.append(f'<li><a href="c{v}{part[0][1]}.xhtml">{v}　{E(heading)}</a><ol>')
        for _,n,t,body in part:
            key='c'+v+n
            nav.append(f'<li><a href="{key}.xhtml">{n}　{E(t)}</a></li>')
            para='\n'.join('<hr/>' if p=='***' else f'<p class="story">{E(p)}</p>' for p in body)
            items[key]=page(t,f'<p class="label">{v}　{E(heading)}　／　{n}</p><h1>{E(t)}</h1><main>{para}</main>')
        nav.append('</ol></li>')
    items['nav']=page(toc,''.join(nav)+'</ol></nav>')
    mod=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    uid=uuid.uuid5(uuid.NAMESPACE_URL,'https://github.com/Auromix/hou-shidai-renlei-shuimian-qishilu/'+lang)
    package=f'<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="{language}"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:{uid}</dc:identifier><dc:title>{name}</dc:title><dc:language>{language}</dc:language><meta property="dcterms:modified">{mod}</meta></metadata><manifest><item id="css" href="style.css" media-type="text/css"/>'
    for k in items:
        prop=' properties="nav"' if k=='nav' else ''
        package+=f'<item id="{k}" href="{k}.xhtml" media-type="application/xhtml+xml"{prop}/>'
    package+='</manifest><spine>'+''.join(f'<itemref idref="{k}"/>' for k in items)+'</spine></package>'
    payload=io.BytesIO()
    with zipfile.ZipFile(payload,'w',compression=zipfile.ZIP_DEFLATED) as book:
        book.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        book.writestr('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        book.writestr('EPUB/package.opf',package)
        book.writestr('EPUB/style.css',CSS+'\np.story+p.story{text-indent:'+('1.25em' if en else '2em')+';}h1{margin-bottom:1.3em;}p.story{margin-bottom:.24em;}')
        for k,s in items.items():book.writestr('EPUB/'+k+'.xhtml',s)
    with zipfile.ZipFile(payload) as book:
        names=set(book.namelist())
        assert book.testzip() is None
        for f in names:
            if f.endswith(('xml','xhtml','opf')):
                node=ET.fromstring(book.read(f))
                for ref in node.iter():
                    if ref.get('href'):assert posixpath.join(posixpath.dirname(f),ref.get('href')) in names
        for v,n,t,body in entries:
            node=ET.fromstring(book.read(f'EPUB/c{v}{n}.xhtml'))
            assert [p.text for p in node.findall('.//{*}p[@class="story"]')]==[x for x in body if x!='***']
    path=Path(out)/(filetitle+'.epub')
    path.write_bytes(payload.getvalue())
    print(path,len(entries))
if __name__=='__main__':
    rows=data()
    for lang in ('zh','en'):make(rows,lang,sys.argv[1] if len(sys.argv)>1 else '.')
