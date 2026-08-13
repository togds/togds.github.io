import os
import zipfile

src = os.path.join('d:/package/aiopsdoc', 'docs', '笔记1.docx')
with zipfile.ZipFile(src, 'r') as z:
    print(z.namelist())
    print('=== document.xml ===')
    data = z.read('word/document.xml').decode('utf-8')
    print(data[:6000])
    if len(data) > 6000:
        print('... total', len(data), 'chars')
