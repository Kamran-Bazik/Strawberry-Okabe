"""Lets Strawberry 1.2.31's own tests run on Windows. Touches tests/ only, nothing that ends up in the program.

Usage: python -I patch_tests.py <strawberry checkout>
Same idea as upstream's later commit 057f93c9b "Fix unit tests on Windows": the helper that copies a test sound kept
the copy open, and Windows does not let TagLib write to such a file. Also "?" cannot be in a Windows file name.
No test is removed except that one file name.
"""
import pathlib
import re
import sys

tests = pathlib.Path(sys.argv[1]) / 'tests/src'


def edit(name, *swaps):
    p = tests / name
    text = p.read_bytes().decode('utf-8')
    for old, new in swaps:
        if text.count(old) != 1:
            sys.exit(f'{name}: expected 1 of {old[:60]!r}, found {text.count(old)}')
        text = text.replace(old, new)
    p.write_bytes(text.encode('utf-8'))
    print('patched', name)


edit('test_utils.h',
     ('#include <QTemporaryFile>\n', '#include <QFile>\n#include <QTemporaryFile>\n'),
     ('class TemporaryResource : public QTemporaryFile {', 'class TemporaryResource : public QFile {'),
     ('  explicit TemporaryResource(const QString &filename, QObject *parent = nullptr);\n',
      '  explicit TemporaryResource(const QString &filename, QObject *parent = nullptr);\n'
      '  ~TemporaryResource() override;\n'))

p = tests / 'test_utils.cpp'
text = p.read_bytes().decode('utf-8')
text, n = re.subn(r'TemporaryResource::TemporaryResource\(.*?\n}\n', '''TemporaryResource::TemporaryResource(const QString &filename, QObject *parent) : QFile(parent) {

  QFile resource(filename);
  if (!resource.open(QIODevice::ReadOnly)) qFatal("Could not open the test resource");
  QTemporaryFile temporary_file(QDir::tempPath() + u"/strawberry_test-XXXXXX."_s + filename.section(u'.', -1, -1));
  temporary_file.setAutoRemove(false);
  if (!temporary_file.open()) qFatal("Could not create a temporary file");
  if (temporary_file.write(resource.readAll()) != resource.size() || !temporary_file.flush()) qFatal("Could not write the temporary file");
  setFileName(temporary_file.fileName());

}

TemporaryResource::~TemporaryResource() {
  remove();
}
''', text, flags=re.S)
if n != 1:
    sys.exit('test_utils.cpp: helper not found')
p.write_bytes(text.encode('utf-8'))
print('patched test_utils.cpp')

edit('songplaylistitem_test.cpp',
     ('    "file with # hash.flac",\n    "file with ? question.flac"));', '    "file with # hash.flac"));'))

for name, count in {'m3uparser': 12, 'plsparser': 3, 'waveformcontroller': 3, 'waveformloader': 6, 'waveformpipeline': 1}.items():
    p = tests / f'{name}_test.cpp'
    text = p.read_bytes().decode('utf-8')
    text, n = re.subn(r'ASSERT_TRUE\((\w+)\.(?:isOpen|open)\(\)\);', r'ASSERT_TRUE(QFile::exists(\1.fileName()));', text)
    if n != count:
        sys.exit(f'{name}: expected {count}, found {n}')
    p.write_bytes(text.encode('utf-8'))
    print('patched', p.name)
