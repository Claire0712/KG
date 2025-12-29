# Knowledge Graph (KG) Project

This repository contains scripts and data related to a Knowledge Graph project.

## Project Structure

```
.
├── .claude/
│   └── settings.local.json  # Claude AI assistant local settings
├── .git/                    # Git version control directory
├── .vscode/                 # VS Code editor configuration
│   └── launch.json          # VS Code launch configurations
├── data/
│   ├── data.json            # General dataset
│   ├── ner_merged.json      # Merged Named Entity Recognition (NER) data
│   └── relation.json        # Core relational data (head, relation, tail)
├── results/
│   ├── codicil_enhanced_links.json # Enhanced relational links (codicil process)
│   ├── knn_enhanced_links.json     # Enhanced relational links (k-NN process)
│   ├── matched_names_summary.csv   # Summary of matched entities/names
│   ├── matched_names.json          # Detailed matched entities/names
│   ├── relation_comparison.txt     # Comparison results for relations
│   └── unique_nodes_from_relations.json # Extracted unique head/tail nodes from relation.json
├── scripts/
│   ├── add_relations_from_csv.py   # Script to add relations from CSV
│   ├── compare_relations.py        # Script to compare relation in relation.json and 'p' in ner_merged.json
│   └── extract_node_in_relation.py # Script to extract unique nodes from relational data
├── check_overlap.py         # Script to check for data overlaps
├── main.py                  # Main entry point for project execution
├── question.md              # Document outlining project-related questions
└── workflow.md              # Document describing the project workflow
```
