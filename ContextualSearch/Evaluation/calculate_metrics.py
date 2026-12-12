
#!/usr/bin/env python3
"""Reproducible evaluation of top-10 search results, using Python standard library.

Inputs (same directory by default): annotation_working(2).xlsx,
 evaluation_rankings.csv, duplicate_groups.json.
Outputs: search_metrics_by_query.csv, search_metrics_summary.csv.

Definitions: relevant iff expert label == 2 for P@10 and MRR@10;
 graded nDCG@10 uses gains (2**label - 1), log2(rank+1), and
 an ideal ranking from the annotated candidate pool for each query.
"""
import argparse
import csv
import json
import math
import statistics
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

NS = {'x': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
METHODS = ['TF-IDF', 'MiniLM', 'E5-small', 'E5-base', 'BGE-M3']


def read_annotation_xlsx(path):
    """Read first sheet of ordinary XLSX without requiring third-party packages."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            shared = [''.join(t.text or '' for t in si.findall('.//x:t', NS))
                      for si in root.findall('x:si', NS)]
        root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        records = []
        for row in root.findall('.//x:sheetData/x:row', NS):
            values = {}
            for cell in row.findall('x:c', NS):
                ref = cell.attrib['r']
                col = ''.join(ch for ch in ref if ch.isalpha())
                v = cell.find('x:v', NS)
                inline = cell.find('x:is', NS)
                if v is not None:
                    values[col] = shared[int(v.text)] if cell.get('t') == 's' else v.text
                elif inline is not None:
                    values[col] = ''.join(t.text or '' for t in inline.findall('.//x:t', NS))
            if row.attrib.get('r') == '1':
                if [values.get(x) for x in 'ABCDE'] != ['query_id', 'query', 'document_id', 'text', 'relevance']:
                    raise ValueError('Unexpected annotation columns in first sheet')
                continue
            if not values:
                continue
            q, doc = values.get('A'), values.get('C')
            raw = values.get('E')
            if raw not in ('0', '1', '2'):
                raise ValueError(f'Missing/invalid relevance at Excel row {row.attrib.get("r")}: {raw!r}')
            records.append((q, int(doc), int(raw)))
    return records


def calculate(annotation, rankings, duplicates):
    # Each document_id belongs to exactly one normalized-text duplicate group.
    doc_group = {}
    for group_num, (_, ids) in enumerate(duplicates.items()):
        for doc_id in ids:
            if int(doc_id) in doc_group:
                raise ValueError(f'Document {doc_id} belongs to multiple duplicate groups')
            doc_group[int(doc_id)] = group_num

    # Key annotations by (query_id, normalized-text group), not raw document ID.
    labels = {}
    for q, doc, label in annotation:
        if doc not in doc_group:
            raise ValueError(f'Annotated document {doc} missing in duplicate_groups.json')
        key = (q, doc_group[doc])
        if key in labels and labels[key] != label:
            raise ValueError(f'Conflicting labels for duplicate text in query {q}: {doc}')
        labels[key] = label

    # Graded ideal DCG is based on ALL unique annotated candidates for that query.
    pool = defaultdict(list)
    for (q, group), label in labels.items():
        pool[q].append(label)

    def dcg(grades):
        return sum((2 ** grade - 1) / math.log2(rank + 1)
                   for rank, grade in enumerate(grades[:10], start=1))

    ideals = {q: dcg(sorted(grades, reverse=True)) for q, grades in pool.items()}
    grouped = defaultdict(list)
    for r in rankings:
        grouped[(r['query_id'], r['method'])].append(r)
    if len(grouped) != 75:
        raise ValueError(f'Expected 75 query/method combinations; found {len(grouped)}')

    per_query = []
    for (q, method), items in sorted(grouped.items()):
        if method not in METHODS:
            raise ValueError(f'Unknown method {method}')
        items.sort(key=lambda r: int(r['rank']))
        if [int(r['rank']) for r in items] != list(range(1, 11)):
            raise ValueError(f'Ranks must be 1..10 for {q} / {method}')
        grades = []
        for r in items:
            doc = int(r['document_id'])
            key = (q, doc_group[doc])
            if key not in labels:
                raise ValueError(f'Missing expert label for {q} / {method} / document {doc}')
            grades.append(labels[key])
        first_relevant = next((i for i, g in enumerate(grades, 1) if g == 2), None)
        per_query.append({
            'query_id': q, 'method': method,
            'precision_at_10': sum(g == 2 for g in grades) / 10,
            'mrr_at_10': 1 / first_relevant if first_relevant else 0.0,
            'ndcg_at_10': dcg(grades) / ideals[q] if ideals[q] else 0.0,
        })

    summary = []
    for method in METHODS:
        rows = [r for r in per_query if r['method'] == method]
        summary.append({'method': method, 'queries': len(rows), **{
            col: statistics.mean(r[col] for r in rows)
            for col in ('precision_at_10', 'mrr_at_10', 'ndcg_at_10')
        }})
    return per_query, summary, len(labels)


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f'{v:.6f}' if isinstance(v, float) else v
                             for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--annotation', default='annotation_working.xlsx')
    parser.add_argument('--rankings', default='evaluation_rankings.csv')
    parser.add_argument('--duplicates', default='duplicate_groups.json')
    parser.add_argument('--output-dir', default='.')
    args = parser.parse_args()
    annotations = read_annotation_xlsx(Path(args.annotation))
    with open(args.rankings, encoding='utf-8-sig', newline='') as f:
        rankings = list(csv.DictReader(f))
    with open(args.duplicates, encoding='utf-8') as f:
        duplicates = json.load(f)
    detail, summary, unique_count = calculate(annotations, rankings, duplicates)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / 'search_metrics_by_query.csv', detail,
              ['query_id', 'method', 'precision_at_10', 'mrr_at_10', 'ndcg_at_10'])
    write_csv(out / 'search_metrics_summary.csv', summary,
              ['method', 'queries', 'precision_at_10', 'mrr_at_10', 'ndcg_at_10'])
    print(f'Annotated rows: {len(annotations)}; unique query/text pairs: {unique_count}')
    print(f'Ranked results: {len(rankings)}; evaluated combinations: {len(detail)}')
    print('Method       P@10     MRR@10   nDCG@10')
    for r in summary:
        print(f"{r['method']:<12} {r['precision_at_10']:.3f}    {r['mrr_at_10']:.3f}    {r['ndcg_at_10']:.3f}")
    print(f'CSV results saved in {out.resolve()}')


if __name__ == '__main__':
    main()
