import json
import os

def separate_nodes():
    # Define paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    unique_nodes_path = os.path.join(base_dir, 'results', 'unique_nodes_from_relations.json')
    ner_merged_path = os.path.join(base_dir, 'data', 'ner_merged.json')
    
    # Output paths in results/ folder with clear names
    output_intersection = os.path.join(base_dir, 'results', 'nodes_intersection.json')
    output_only_relations = os.path.join(base_dir, 'results', 'nodes_unique_to_relations.json')
    output_only_ner = os.path.join(base_dir, 'results', 'nodes_unique_to_ner.json')

    print(f"Loading unique nodes from: {unique_nodes_path}")
    print(f"Loading NER data from: {ner_merged_path}")

    try:
        # Load data
        with open(unique_nodes_path, 'r', encoding='utf-8') as f:
            relation_nodes_list = json.load(f) # List of strings

        with open(ner_merged_path, 'r', encoding='utf-8') as f:
            ner_data_list = json.load(f) # List of dicts

        # Create sets of lowercase names for comparison
        # We use sets for O(1) lookup
        rel_lower_set = set(name.strip().lower() for name in relation_nodes_list if isinstance(name, str))
        
        # Build ner_lower_set carefully
        ner_lower_set = set()
        for item in ner_data_list:
            if 'name' in item and isinstance(item['name'], str):
                ner_lower_set.add(item['name'].strip().lower())

        print("Performing case-insensitive comparison...")

        # 1. Intersection: Nodes in NER that imply existence in Relation (case-insensitive match)
        # We prefer keeping the NER object structure (with labels)
        intersection_data = []
        # We also need to track what we've added to avoid duplicates if NER has "Apple" and "apple" 
        # but user might want both if they are distinct entries in NER. 
        # However, typically intersection lists unique entities. 
        # Let's keep all matching NER entries.
        for item in ner_data_list:
            name = item.get('name', '')
            if isinstance(name, str) and name.strip().lower() in rel_lower_set:
                intersection_data.append(item)

        # 2. Only in Relations: Nodes in Relation NOT found in NER (case-insensitive)
        only_relations_data = []
        for name in relation_nodes_list:
            if isinstance(name, str) and name.strip().lower() not in ner_lower_set:
                only_relations_data.append({
                    "name": name,
                    "label": "Unknown"
                })

        # 3. Only in NER: Nodes in NER NOT found in Relation (case-insensitive)
        only_ner_data = []
        for item in ner_data_list:
            name = item.get('name', '')
            if isinstance(name, str) and name.strip().lower() not in rel_lower_set:
                only_ner_data.append(item)

        # Save files
        def save_json(path, data, desc):
            # Sort by name for consistency, handling potential missing 'name' keys safely
            data.sort(key=lambda x: x.get('name', '').lower())
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            print(f"Saved {desc} ({len(data)} items) to: {path}")

        save_json(output_intersection, intersection_data, "Intersection nodes")
        save_json(output_only_relations, only_relations_data, "Nodes unique to Relations")
        save_json(output_only_ner, only_ner_data, "Nodes unique to NER")

    except FileNotFoundError as e:
        print(f"Error: File not found - {e}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    separate_nodes()