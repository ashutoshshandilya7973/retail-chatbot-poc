"""Knowledge-document retrieval: heading-based chunking + BM25 (pure Python, no vector DB)."""
import math
import re
from collections import Counter
from . import config

STOP = set("a an the is are was were be to of in on for and or if it its this that with as at by from do does can i you my me we our your what which how when where who whom will would should any".split())


def tokenize(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


class KnowledgeBase:
    def __init__(self, path=config.KB_PATH):
        self.chunks = self._load(path)
        self.tokens = [tokenize(" ".join([c["title"]] * 4) + " " + c["text"]) for c in self.chunks]
        self.avg = sum(len(t) for t in self.tokens) / max(len(self.tokens), 1)
        df = Counter(w for toks in self.tokens for w in set(toks))
        n = len(self.tokens)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    @staticmethod
    def _load(path):
        chunks, h2, title, buf = [], "", None, []

        def flush():
            if title and "".join(buf).strip():
                chunks.append({"title": title, "text": "\n".join(buf).strip()})

        for line in open(path, encoding="utf-8").read().splitlines():
            if line.startswith("## ") or line.startswith("### "):
                flush()
                buf = []
                if line.startswith("## "):
                    h2, title = line[3:].strip(), line[3:].strip()
                else:
                    title = f"{h2} > {line[4:].strip()}"
            elif title:
                buf.append(line)
        flush()
        return chunks

    def search(self, query, k=3):
        q = tokenize(query)
        scored = []
        for i, toks in enumerate(self.tokens):
            tf, dl, score = Counter(toks), len(toks), 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    score += self.idf.get(w, 0) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * dl / self.avg))
            if score > 0:
                # bonus when the query names the section itself (e.g. "delivery", "return policy")
                tt = set(tokenize(self.chunks[i]["title"].split(">")[-1]))
                if tt:
                    score += 3 * len(tt & set(q)) / len(tt)
                scored.append((score, i))
        scored.sort(reverse=True)
        return [{**self.chunks[i], "score": round(s, 3)} for s, i in scored[:k]]
