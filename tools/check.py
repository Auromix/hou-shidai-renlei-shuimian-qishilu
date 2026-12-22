"""Verify that a published EPUB, chapter text, and both reading lists correspond."""
from collections import Counter, defaultdict
from itertools import combinations
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from catalog import HAN, NOTES, ROOT, read
from epub import validate

LINK=re.compile(r'\]\((https?://[^\s]+?)\)(?=[^a-zA-Z0-9_/.)]|$)')

def check():
    chapters=read()
    target=ROOT/'book.epub'
    validate(target)
    reference_urls=set()
    sequences=defaultdict(list)
    counts=Counter()
    with ZipFile(target) as z:
        files=set(z.namelist())
        package=ET.fromstring(z.read('EPUB/package.opf'))
        spine=[node.get('idref') for node in package.findall('.//{*}itemref')]
        expected=['ch'+v+n for v,n in chapters]
        assert [s for s in spine if s.startswith('ch')]==expected
        assert {f for f in files if f.startswith('EPUB/ch')}=={'EPUB/'+s+'.xhtml' for s in expected}
        for (v,n),(title,count,path,source) in chapters.items():
            counts[v]+=count
            assert source.strip()==(ROOT/path).read_text(encoding='utf-8').strip()
            body,notes=source.split(NOTES)
            used=set(re.findall(r'\[(\d+)\]',body))
            refs=re.findall(r'(?m)^\[(\d+)\]',notes)
            assert len(refs)==len(set(refs)),('重复编号',path,refs)
            assert used.issubset(refs),('正文注释缺失',path,used-set(refs))
            url_list=LINK.findall(source)
            reference_urls.update(url_list)
            doc=ET.fromstring(z.read('EPUB/ch'+v+n+'.xhtml'))
            text=''.join(doc.find('.//{*}body').itertext())
            assert '](http' not in text and '**' not in text, ('格式未转换',path)
            assert ''.join(HAN.findall(text)).endswith(''.join(HAN.findall(LINK.sub(']',source)))), ('正文不一致',path)
            urls=[a.get('href') for a in doc.findall('.//{*}a') if a.get('href','').startswith('http')]
            assert urls==url_list, ('链接不一致',path)
            cleaned=''.join(HAN.findall(body))
            for key in set(cleaned[i:i+20] for i in range(0,len(cleaned)-19) if ord(cleaned[i])%4==0):
                sequences[key].append(v+n)
        for list_file in ['README.md','GUIDE.md']:
            md=(ROOT/list_file).read_text(encoding='utf-8')
            for path in re.findall(r'\]\(([^\)]+)\)',md):
                if not path.startswith(('https://','http://','#')):
                    assert (ROOT/path.split('#')[0]).is_file(),(list_file,path)
            if list_file=='README.md':
                assert all('('+row[2]+')' in md for row in chapters.values())
                assert f'{sum(counts.values()):,}' in md
    matched=Counter()
    for occurrences in sequences.values():
        if len(occurrences)>1:matched.update(combinations(occurrences,2))
    for pair,amount in matched.most_common():
        if amount<10:break
        print('请复核跨章相似文字',pair,amount)
    for vol,amount in counts.items():
        print(f'卷 {vol}　{amount:>7,} 汉字')
    print(f'共 {len(chapters)} 章，{sum(counts.values()):,} 个正文汉字，{len(reference_urls)} 个不同的章末或文中来源链接。')
    print('EPUB 结构、正文章节与链接、阅读路径通过检查。外部链接内容与专业结论须另行审核。')
if __name__=='__main__': check()
