import json
import os

def extract_nodes():
    # Define paths relative to the script location or project root
    # Assuming script is run from project root or scripts folder, let's try to be robust
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_file = os.path.join(base_dir, 'data', 'relation.json')
    output_file = os.path.join(base_dir, 'results', 'unique_nodes_from_relations.json')
    
    print(f"Reading from: {input_file}")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        nodes = set()
        
        for item in data:
            if 'head' in item:
                nodes.add(item['head'])
            if 'tail' in item:
                nodes.add(item['tail'])
                
        sorted_nodes = sorted(list(nodes))
        
        print(f"Found {len(sorted_nodes)} unique nodes.")
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(sorted_nodes, f, indent=4, ensure_ascii=False)
            
        print(f"Saved unique nodes to: {output_file}")
        
    except FileNotFoundError:
        print(f"Error: File not found at {input_file}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    extract_nodes()
