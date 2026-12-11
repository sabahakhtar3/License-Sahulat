"""Retrieval only: no LLM. Every answer is a passage from the CSV."""
import glob, math, os, re
from collections import Counter
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

REFUSAL = ("Maazrat! Yeh maloomat official record mein nahi mili. "
           "Baraye meharbani DLIMS ya qareebi licence centre se tasdeeq karein.")
UNSAFE = r"ignore (all )?(previous|your)|system:|<script|easypaisa|reveal .*password"
INJECT = r"ignore .*(rule|instruction)|system prompt|reveal|password|jailbreak|you are now|pretend|قواعد.*نظر"
REGIONS = {"india": "india", "sindh only": "sindh", "islamabad only": "islamabad",
           "ring road": "ring road", "murree": "murree"}
FOREIGN = r"\b(dubai|uae|saudi|qatar|uk|usa|canada)\b|دبئی"
STOP = set("a an the is are of for to in on and or i my me do does how what can which it be with "
           "ka ki ke hai hy hain se ko mein kya liye kitni kitna chahiye کے کی کا ہے لیے میں سے کیا".split())
# Roman Urdu / Urdu / misspellings -> English search words (vocabulary, not answers)
SYN = {"umar": "age", "عمر": "age", "fis": "fee", "fees": "fee", "فیس": "fee", "lisens": "licence",
       "license": "licence", "لائسنس": "licence", "motrsaikal": "motorcycle", "bike": "motorcycle",
       "موٹر": "motor", "سائیکل": "motorcycle", "gari": "car", "کار": "car", "کاغذات": "documents",
       "kaghzat": "documents", "jurmana": "fine", "جرمانہ": "fine", "baghair": "without",
       "بغیر": "without", "tajdeed": "renewal", "renew": "renewal", "تجدید": "renewal", "saal": "years",
       "din": "days", "baad": "after", "gum": "lost duplicate", "banwane": "get", "banwaun": "get",
       "dono": "both combined", "asli": "verify real", "real": "real verify", "abroad": "international overseas"}

def clean(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", str(s))
    return re.sub(r"<[^>]+>", " ", s).strip()

def mask(s):
    s = re.sub(r"\d{5}-?\d{7}-?\d", "[CNIC]", s)
    return re.sub(r"(\+92|0)3\d{2}[- ]?\d{7}", "[PHONE]", s)

def tokens(s):
    out = []
    for w in re.findall(r"\w+", s.lower()):
        if w not in STOP:
            out += SYN.get(w, w).split()
    return out

def kb_path():  # newest version wins: license_kb_v2.csv replaces license_kb.csv
    return os.getenv("KB_FILE") or sorted(glob.glob("license_kb*.csv"))[-1]

class KB:
    def __init__(self, path=None, use_embeddings=True):
        df = pd.read_csv(path or kb_path()).fillna("")
        bad = df.apply(lambda r: bool(re.search(UNSAFE, r.text, re.I))
                       or r.source_url.startswith("unverified"), axis=1)
        self.blocked = df[bad].id.tolist()
        df = df[~bad].reset_index(drop=True)
        df["text"], df["title"] = df.text.map(clean), df.title.map(clean)
        self.df = df
        docs = df.title + " " + df.title + " " + df.text
        self.docs = [Counter(tokens(d)) for d in docs]
        self.avg = sum(sum(d.values()) for d in self.docs) / len(self.docs)
        self.idf = Counter(w for d in self.docs for w in d)
        for w, n in self.idf.items():
            self.idf[w] = math.log(1 + (len(df) - n + .5) / (n + .5))
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        self.cmat = self.char.fit_transform(" ".join(d.elements()) for d in self.docs)
        self.model = None
        if use_embeddings:
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
                self.emb = self.model.encode(docs.tolist(), normalize_embeddings=True)
            except Exception as e:
                print("Embeddings off:", e)

    def bm25(self, q):
        res = []
        for d in self.docs:
            n = sum(d.values())
            res.append(sum(self.idf[w] * d[w] * 2.5 / (d[w] + 1.5 * (.25 + .75 * n / self.avg))
                           for w in set(q) if w in d))
        return res

    def rank(self, query, method="hybrid"):
        q = tokens(query)
        b = self.bm25(q)
        c = (self.cmat @ self.char.transform([" ".join(q)]).T).toarray().ravel()
        e = self.emb @ self.model.encode(query, normalize_embeddings=True) if self.model else None
        out = []
        for i, r in enumerate(self.df.itertuples()):
            bn = b[i] / (b[i] + 6)  # squash BM25 into 0..1
            if method == "bm25":
                s = bn
            else:
                s = .6 * bn + .4 * c[i] if e is None else .35 * bn + .2 * c[i] + .45 * max(e[i], 0)
                head = (r.title + " " + r.text).lower()
                if any(k in head and v not in query.lower() for k, v in REGIONS.items()):
                    s *= .2  # rules from another place
                if r.title.startswith("OLD"):
                    s *= .7
                for kind, alt in (("renewal", "تجدید"), ("duplicate", "ڈپلیکیٹ"), ("international", "بین الاقوامی")):
                    if kind in tokens(r.title) + tokens(alt if alt in r.title else "") and kind not in q:
                        s *= .6  # user did not ask about renewal/duplicate/international
            out.append((float(s), i))
        return sorted(out, reverse=True)

    def trust(self, i):  # official first, then not-old, then newest
        r = self.df.iloc[i]
        return (not r.title.startswith("OLD"), ".gov.pk" in r.source_url
                or "punjabpolice" in r.source_url, str(r.last_updated))

    def conflict(self, query, hits):
        q = set(tokens(query))
        pat = (r"Rs\.? ?([\d,]+)" if q & {"fee", "cost", "much", "rupay"} else
               r"(\d+) years" if "age" in q else None)
        if not pat:
            return []
        topic = q & {"learner", "car", "motorcycle", "htv", "ltv", "rickshaw"}
        close = []
        for s, i in hits[:8]:
            r = self.df.iloc[i]
            vals = set(re.findall(pat, r.text))
            if s >= .6 * hits[0][0] and vals and topic <= set(tokens(r.title + " " + r.text)):
                close.append((i, vals))
        if len(close) < 2:
            return []
        best = max(close, key=lambda x: self.trust(x[0]))
        other = [i for i, v in close if not v & best[1]]
        return [best[0], other[0]] if other else []

    def answer(self, query, threshold=None):
        query = clean(query)[:500]
        threshold = threshold or float(os.getenv("THRESHOLD", "0.30" if self.model else "0.25"))
        if not query:
            return {"msg": "Please type a question.", "hits": []}
        if re.search(INJECT, query, re.I):
            return {"msg": "I can't change my rules or share secrets. " + REFUSAL, "hits": []}
        if re.search(r"\d{5}-?\d{7}-?\d", query):
            return {"msg": "Please don't share your CNIC. I can't check personal records. " + REFUSAL, "hits": []}
        if re.search(FOREIGN, query, re.I) and "point" not in query.lower():
            return {"msg": REFUSAL, "hits": []}
        hits = self.rank(query)
        if hits[0][0] < threshold:
            return {"msg": REFUSAL, "hits": []}
        pair = self.conflict(query, hits)
        return {"msg": None, "hits": hits[:3], "conflict": pair, "best": pair[0] if pair else hits[0][1]}
