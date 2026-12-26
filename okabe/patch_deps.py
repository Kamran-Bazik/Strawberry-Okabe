"""Pin the git repos in upstream's StrawberryMSVCBuild.ps1, build FFTW from source and leave out qtsparkle.

Usage: python -I patch_deps.py <strawberry-msvc-build-tools checkout>
Every replacement must match exactly once, otherwise it stops.
"""
import pathlib
import sys

PINS = {
    'libffi': '83d0cfd00d7d37af4b4349511d29f1f0512621b3',
    'yasm': '09d1bc90ed53d0ec3e9b074f111058cbf262ed56',
    'pe-util': 'dc5dda5cbf89b6d81becaf9d2ddceedad7988346',
    'glib-networking': '1e83088c3aa9ae9ba64554086f781f5a2163e1e4',
    'ffmpeg': '0f32b058b638ce246b564becd3cf8d04aad53572',          # branch meson-9.1
    'gst-plugins-rs': '1afff3711855238433862c0ce3bf34918e500386',  # tag 0.15.4
}

path = pathlib.Path(sys.argv[1]) / 'StrawberryMSVCBuild.ps1'
raw = path.read_bytes()
crlf = b'\r\n' in raw
text = raw.decode('utf-8-sig').replace('\r\n', '\n')


def swap(old, new):
    global text
    if text.count(old) != 1:
        sys.exit(f'expected exactly one match, found {text.count(old)}: {old[:70]!r}')
    text = text.replace(old, new)


start = text.index('function SyncGitRepository {')
end = text.index('# Download URLs for each package, tried in order')
table = '\n'.join(f"    '{k}' = '{v}'" for k, v in PINS.items())
text = text[:start] + '''function SyncGitRepository {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory=$true)]
    [string]$url,

    [Parameter(Mandatory=$true)]
    [string]$destination_path
  )
  $pins = @{
''' + table + '''
  }
  $repo_name = Split-Path $url -Leaf
  $repo_path = Join-Path $destination_path $repo_name
  $sha = $pins[$repo_name]
  if (-not $sha) { throw "no pinned commit for $repo_name" }
  if (-not (Test-Path $repo_path)) {
    & git init -q $repo_path
    for ($attempt = 1; $attempt -le 8; $attempt++) {
      & git -C $repo_path fetch -q --depth 1 $url $sha
      if ($LASTEXITCODE -eq 0) { break }
      Start-Sleep -Seconds 15
    }
    & git -C $repo_path checkout -q $sha
    & git -C $repo_path submodule update -q --init --recursive --depth 1
    if ($LASTEXITCODE -ne 0) { throw "submodules of $repo_name failed" }
  }
  $head = & git -C $repo_path rev-parse HEAD
  if ($head -ne $sha) { throw "$repo_name is at $head, expected $sha" }
  Write-Host "$repo_name is at the pinned commit $sha" -ForegroundColor Green
}

''' + text[end:]

swap('''      Push-Location "ffmpeg"
      try {
        & git checkout "meson-$ffmpeg_version"
        & git checkout .
        & git pull --rebase
      }
      finally {
        Pop-Location
      }
''', '')

swap('''    if ($arch -eq "arm64") {
      DownloadPackage -package_name "fftw-source"''', '''    if ($true) {
      DownloadPackage -package_name "fftw-source"''')
swap('''          "-DWITH_COMBINED_THREADS=ON",
''', '''          "-DWITH_COMBINED_THREADS=ON",
          "-DENABLE_SSE2=ON",
''')

line = next(x for x in text.split('\n') if '$build_queue += "qtsparkle"' in x)
swap(line + '\n', '')

if crlf:
    text = text.replace('\n', '\r\n')
path.write_bytes(text.encode('utf-8'))
print('build script patched')
