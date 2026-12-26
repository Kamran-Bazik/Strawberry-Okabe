"""The Okabe source changes for Strawberry 1.2.31: portable data folder, own name, own single-instance name.

Usage: python -I patch.py <strawberry checkout>
Every replacement must match the expected number of times, otherwise it stops.
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
NAME = 'Strawberry Music Player (Okabe build)'


def edit(name, *swaps):
    p = root / name
    text = p.read_bytes().decode('utf-8')
    for old, new, count in swaps:
        if text.count(old) != count:
            sys.exit(f'{name}: expected {count} of {old[:60]!r}, found {text.count(old)}')
        text = text.replace(old, new)
    p.write_bytes(text.encode('utf-8'))
    print('patched', name)


# Everything the app stores goes to <folder of the exe>/data instead of the registry, %LOCALAPPDATA% and %TEMP%.
edit('src/core/standardpaths.h',
     ('  static QString WritableLocation(const StandardLocation type);\n',
      '  static QString WritableLocation(const StandardLocation type);\n'
      '#ifdef Q_OS_WIN32\n'
      '  static QString PortableDataPath();\n'
      '#endif\n', 1))
edit('src/core/standardpaths.cpp',
     ('#include "standardpaths.h"\n',
      '#include "standardpaths.h"\n\n#ifdef Q_OS_WIN32\n#  include <windows.h>\n#endif\n', 1),
     ('QString StandardPaths::WritableLocation(const StandardLocation type) {\n',
      '''#ifdef Q_OS_WIN32
QString StandardPaths::PortableDataPath() {

  static const QString data_path = []() {
    // Asked from Windows, so it does not depend on QCoreApplication being there already.
    QString filename(32768, u'\\0');
    filename.truncate(static_cast<qsizetype>(GetModuleFileNameW(nullptr, reinterpret_cast<wchar_t*>(filename.data()), 32768)));
    const QString path = QDir::fromNativeSeparators(filename).section(u'/', 0, -2) + u"/data"_s;
    QDir().mkpath(path + u"/cache"_s);
    QDir().mkpath(path + u"/temp"_s);
    return path;
  }();
  return data_path;

}
#endif

QString StandardPaths::WritableLocation(const StandardLocation type) {

#ifdef Q_OS_WIN32
  switch (type) {
    case StandardLocation::AppDataLocation:
    case StandardLocation::AppLocalDataLocation:
    case StandardLocation::AppConfigLocation:
      return PortableDataPath();
    case StandardLocation::CacheLocation:
      return PortableDataPath() + u"/cache"_s;
    case StandardLocation::TempLocation:
      return PortableDataPath() + u"/temp"_s;
    default:
      break;
  }
#endif
''', 1))
edit('src/core/settings.cpp',
     ('#include "settings.h"\n', '#include "settings.h"\n#ifdef Q_OS_WIN32\n#  include "standardpaths.h"\n#endif\n', 1),
     ('#else\n    : QSettings(parent) {}\n',
      '#elif defined(Q_OS_WIN32)\n'
      '    : QSettings(StandardPaths::PortableDataPath() + u"/strawberry.ini"_s, QSettings::IniFormat, parent) {}\n'
      '#else\n    : QSettings(parent) {}\n', 1),
     ('#else\n    : QSettings(scope, parent) {}\n',
      '#elif defined(Q_OS_WIN32)\n'
      '    : QSettings(StandardPaths::PortableDataPath() + u"/strawberry.ini"_s, QSettings::IniFormat, parent) { Q_UNUSED(scope) }\n'
      '#else\n    : QSettings(scope, parent) {}\n', 1))

# Name: window title, About, tray tooltip, version resource, exe. Its own single-instance name, so it can run beside the official app.
edit('src/main.cpp',
     ('setApplicationDisplayName(u"Strawberry Music Player"_s)', f'setApplicationDisplayName(u"{NAME}"_s)', 1),
     ('KDSingleApplication single_app(QCoreApplication::applicationName().toLower(),',
      'KDSingleApplication single_app(QCoreApplication::applicationName().toLower() + u"-okabe"_s,', 2))
edit('src/core/mainwindow.cpp', ('setWindowTitle(u"Strawberry Music Player"_s);', f'setWindowTitle(u"{NAME}"_s);', 1))
edit('src/core/mainwindow.ui', ('<string>Strawberry Music Player</string>', f'<string notr="true">{NAME}</string>', 1))
edit('src/systemtrayicon/qtsystemtrayicon.cpp',
     ('setToolTip(QCoreApplication::applicationName());', 'setToolTip(u"Strawberry (Okabe build)"_s);', 2))
edit('src/dialogs/aboutdialog.cpp',
     ('  ret += tr("Version %1").arg(QCoreApplication::applicationVersion());\n',
      '  ret += tr("Version %1").arg(QCoreApplication::applicationVersion());\n'
      '  ret += "<br /><b>Okabe build</b>: unofficial and unsigned, not made or supported by the Strawberry authors."_L1;\n', 1))
edit('dist/windows/windres.rc.in',
     ('"FileDescription", "Strawberry Music Player"', f'"FileDescription", "{NAME}"', 1),
     ('"InternalName", "strawberry"', '"InternalName", "strawberry-okabe"', 1),
     ('"OriginalFilename", "strawberry.exe"', '"OriginalFilename", "strawberry-okabe.exe"', 1),
     ('"ProductName", "Strawberry"', '"ProductName", "Strawberry (Okabe build)"', 1))
edit('CMakeLists.txt',
     ('add_executable(strawberry)\n',
      'add_executable(strawberry)\nset_target_properties(strawberry PROPERTIES OUTPUT_NAME strawberry-okabe)\n', 1))
