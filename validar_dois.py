#!/usr/bin/env python3
"""Valida los DOIs del paper contra Crossref y compara autor, anio, revista, volumen y pagina."""
import csv, re, sys, time, difflib
import requests

MAILTO = "daniel.benjumea@estudiantat.upc.edu"   # <-- pon tu email (Crossref "polite pool")

REFS = [
 (1,  "10.1016/S0140-6736(18)31320-5", "Type 1 diabetes", "DiMeglio", 2018, "Lancet", "391", "2449"),
 (2,  "10.1101/cshperspect.a007732", "Genetics of type 1 diabetes", "Noble", 2012, "Cold Spring Harb Perspect Med", "2", "a007732"),
 (3,  "10.3389/fimmu.2021.765264", "Prevalence of inflammatory pathways over immuno-tolerance in peripheral blood mononuclear cells of recent-onset type 1 diabetes", "Santos", 2022, "Front Immunol", "12", "765264"),
 (4,  "10.3389/fimmu.2025.1703839", "Peripheral blood gene expression stratifies rate of progression to type 1 diabetes in autoantibody-positive children in the TEDDY study", "Hee", 2025, "Front Immunol", "16", "1703839"),
 (5,  "10.1210/jc.2007-0979", "Gene expression in peripheral blood mononuclear cells from children with diabetes", "Kaizer", 2007, "J Clin Endocrinol Metab", "92", "3705"),
 (6,  "10.1186/1471-2164-7-115", "Cell-type specific gene expression profiles of leukocytes in human peripheral blood", "Palmer", 2006, "BMC Genomics", "7", "115"),
 (7,  "10.1038/sj.gene.6364098", "Expression levels for many genes in human peripheral blood cells are highly sensitive to ex vivo incubation", "Baechler", 2004, "Genes Immun", "5", "347"),
 (8,  "10.1093/nar/30.1.207", "Gene Expression Omnibus: NCBI gene expression and hybridization array data repository", "Edgar", 2002, "Nucleic Acids Res", "30", "207"),
 (9,  "10.1093/bioinformatics/btm254", "GEOquery: a bridge between the Gene Expression Omnibus (GEO) and BioConductor", "Davis", 2007, "Bioinformatics", "23", "1846"),
 (10, "10.1073/pnas.0914005107", "Independent filtering increases detection power for high-throughput experiments", "Bourgon", 2010, "Proc Natl Acad Sci", "107", "9546"),
 (11, "10.1093/nar/gkv007", "limma powers differential expression analyses for RNA-sequencing and microarray studies", "Ritchie", 2015, "Nucleic Acids Res", "43", "e47"),
 (12, "10.2202/1544-6115.1027", "Linear models and empirical Bayes methods for assessing differential expression in microarray experiments", "Smyth", 2004, "Stat Appl Genet Mol Biol", "3", ""),
 (13, "10.1111/j.2517-6161.1995.tb02031.x", "Controlling the false discovery rate: a practical and powerful approach to multiple testing", "Benjamini", 1995, "J R Stat Soc Series B", "57", "289"),
 (14, "10.1038/75556", "Gene Ontology: tool for the unification of biology", "Ashburner", 2000, "Nat Genet", "25", "25"),
 (15, "10.1016/j.xinn.2021.100141", "clusterProfiler 4.0: A universal enrichment tool for interpreting omics data", "Wu", 2021, "Innovation", "2", "100141"),
 (16, "10.1073/pnas.0506580102", "Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles", "Subramanian", 2005, "Proc Natl Acad Sci", "102", "15545"),
 (17, "10.1038/nri2925", "Type 2 diabetes as an inflammatory disease", "Donath", 2011, "Nat Rev Immunol", "11", "98"),
]

def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()

def years(w):
    ys = set()
    for k in ("published-print", "published-online", "issued", "published"):
        try:
            ys.add(w[k]["date-parts"][0][0])
        except Exception:
            pass
    return ys

def check(ref):
    n, doi, title, author, year, journal, vol, page = ref
    out = {"ref": n, "doi": doi, "status": "OK", "notes": []}
    try:
        r = requests.get(f"https://api.crossref.org/works/{doi}",
                         params={"mailto": MAILTO}, timeout=20)
    except requests.RequestException as e:
        out["status"] = "ERROR"; out["notes"].append(f"red: {e}"); return out
    if r.status_code == 404:
        out["status"] = "NO EXISTE"; out["notes"].append("DOI no encontrado en Crossref"); return out
    if r.status_code != 200:
        out["status"] = "ERROR"; out["notes"].append(f"HTTP {r.status_code}"); return out
    w = r.json()["message"]
    crt = (w.get("title") or [""])[0]
    sim = difflib.SequenceMatcher(None, norm(title), norm(crt)).ratio()
    if sim < 0.85:
        out["status"] = "REVISAR"; out["notes"].append(f"titulo distinto (sim={sim:.2f}): {crt}")
    fam = [a.get("family", "") for a in w.get("author", [])]
    if not fam or norm(author) not in norm(fam[0]):
        out["status"] = "REVISAR"; out["notes"].append(f"1er autor Crossref: {fam[0] if fam else 'n/d'}")
    ys = years(w)
    if year not in ys:
        out["status"] = "REVISAR"; out["notes"].append(f"anio paper={year}, Crossref={sorted(ys)}")
    cont = " ".join(w.get("container-title", []) + w.get("short-container-title", []))
    first_word = norm(journal).split()[0]
    if first_word not in norm(cont):
        out["status"] = "REVISAR"; out["notes"].append(f"revista Crossref: {cont}")
    if str(w.get("volume", "")) != vol:
        out["status"] = "REVISAR"; out["notes"].append(f"volumen paper={vol}, Crossref={w.get('volume')}")
    if page:
        pg = str(w.get("page", "")).split("-")[0] or str(w.get("article-number", ""))
        if norm(page) != norm(pg):
            out["status"] = "REVISAR"; out["notes"].append(f"pagina paper={page}, Crossref={pg or 'n/d'}")
    if w.get("is-referenced-by-count") is not None:
        out["notes"].append(f"citado {w['is-referenced-by-count']}x")
    return out

if __name__ == "__main__":
    rows = []
    for ref in REFS:
        res = check(ref)
        rows.append(res)
        print(f"[{res['ref']:>2}] {res['status']:<10} {res['doi']}  | " + " ; ".join(res["notes"]))
        time.sleep(0.5)
    with open("doi_validation.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["ref", "doi", "status", "notes"])
        for r in rows:
            wr.writerow([r["ref"], r["doi"], r["status"], " ; ".join(r["notes"])])
    bad = [r for r in rows if r["status"] in ("NO EXISTE", "ERROR")]
    sys.exit(1 if bad else 0)
