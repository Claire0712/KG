 #!/usr/bin/env python3
import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / 'results' / 'matched_names_summary.csv'
REL_PATH = ROOT / 'data' / 'relation.json'


def extract_literal(raw: str) -> str:
    # try to find a JSON-like "value": "..."
    m = re.search(r'"value"\s*:\s*"([^\"]+)"', raw)
    if m:
        return m.group(1)
    # fallback: strip quotes and commas
    return raw.strip().strip('"').strip(',').strip()


def main():
    if not CSV_PATH.exists():
        print('CSV not found:', CSV_PATH)
        return
    if not REL_PATH.exists():
        print('relation.json not found:', REL_PATH)
        return

    with REL_PATH.open('r', encoding='utf-8') as f:
        try:
            relations = json.load(f)
        except Exception as e:
            print('Failed to load relation.json:', e)
            return

    existing = set()
    for r in relations:
        key = (r.get('head'), r.get('relation'), r.get('tail'))
        existing.add(key)

    added = 0
    new_relations = []
    with CSV_PATH.open('r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ner = row.get('ner_name', '').strip()
            ex_type = (row.get('example_type') or '').strip()
            ex_val = (row.get('example_value') or '').strip()
            if not ner or not ex_type or not ex_val:
                continue

            tail = None
            if ex_type == 'uri':
                tail = ex_val
            else:
                tail = extract_literal(ex_val)

            new_entry = {'head': ner, 'relation': 'sameAs', 'tail': tail}
            key = (new_entry['head'], new_entry['relation'], new_entry['tail'])
            if key in existing:
                continue
            relations.append(new_entry)
            existing.add(key)
            new_relations.append(new_entry)
            added += 1

    # ensure results folder exists and write the added relations separately
    results_dir = ROOT / 'results'
    results_dir.mkdir(parents=True, exist_ok=True)
    add_file = results_dir / 'add_relation.json'

    with add_file.open('w', encoding='utf-8') as f:
        json.dump(new_relations, f, ensure_ascii=False, indent=2)

    if added:
        with REL_PATH.open('w', encoding='utf-8') as f:
            json.dump(relations, f, ensure_ascii=False, indent=2)

    print(f'Completed. Added {added} new relation(s) to {REL_PATH}; wrote {len(new_relations)} new relation(s) to {add_file}')


if __name__ == '__main__':
    main()
