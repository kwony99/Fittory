# escape_src.py SRC DST - KO"text" -> FString(TEXT("\uXXXX..")), every other non-ASCII char -> \uXXXX (MSVC code-page safe)
import re, sys
s = open(sys.argv[1], encoding='utf-8').read()
def esc(t):
    return ''.join(c if ord(c) < 128 else '\\u%04X' % ord(c) for c in t)
s = re.sub(r'KO"((?:[^"\\]|\\.)*)"', lambda m: 'FString(TEXT("%s"))' % esc(m.group(1)), s)
s = esc(s)
assert 'KO"' not in s and all(ord(c) < 128 for c in s)
open(sys.argv[2], 'w', encoding='utf-8', newline='\r\n').write(s)
print('written', sys.argv[2], s.count('FString(TEXT("\\u'), 'korean strings')
