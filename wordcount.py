"""Count prose words in an article (no code blocks, tables, HTML comments, image lines, link URLs)."""
import re
import sys

s = open(sys.argv[1]).read()
s = re.sub(r"```.*?```", "", s, flags=re.S)
s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
s = "\n".join(l for l in s.splitlines() if not l.strip().startswith("|"))
s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
print(len(re.findall(r"[A-Za-z0-9$][\w'.,%$/-]*", s)))
